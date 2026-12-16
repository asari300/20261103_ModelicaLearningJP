#!/usr/bin/env python3
"""手元の omc で掃引・感度・動的最適化を実行し、結果の表を data/optimization-om/ に書き直す（S137、L3-1・L3-3・L3-4）。

使い方（リポジトリ直下）: python3 src/Modelica/optimization-experiments/refresh_optimization_om.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_optimization_om.py）は書いた CSV から作り、omc を要らない
- モデルは一時フォルダで buildModel し、できた実行体を -override などの旗で何度も動かす（再コンパイルしない）
- 作業用のビルド物と結果ファイルは一時フォルダに置き、コミットしない。書くのは data/optimization-om/ の CSV と provenance.json だけ
- 実行時間は回ごとに変わるので CSV に入れない（標準出力に桁だけ出す）
- 参照の計算（暗黙 Euler の離散化での最適解）は標準ライブラリだけの Python。omc の結果と同じ問題を解いて照合する
"""
import csv
import datetime
import json
import math
import re
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import fig_identification as ident  # noqa: E402  C・G・TOUT・Q と閉形式の感度

OUT = ROOT / 'data/optimization-om'
SRC = ROOT / 'src/Modelica/optimization-experiments'
MSL = '4.1.0'
PKG = 'OptimizationExperiments'
TIMEOUT = 600

GRID_R = (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
GRID_CAP = (2.0, 3.0, 4.0, 5.0, 6.0, 8.0)
SENS_T = 10000.0
SENS_TOLS = ('1e-6', '1e-8', '1e-10')
FD_STEPS = (1e-1, 1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-8)


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([r.get(c, '') for c in columns] for r in rows)


def omc_run(omc, mos, cwd):
    done = subprocess.run([omc, str(mos)], cwd=cwd, capture_output=True, text=True, timeout=1800)
    return done.stdout + done.stderr


def build(omc, tmp, name, loads, options, builds):
    """一時フォルダ tmp/name に、loads を読み込み、options を設定して、builds の buildModel を実行する。実行体のフォルダを返す。"""
    folder = Path(tmp) / name
    folder.mkdir()
    lines = [f'setCommandLineOptions("{o}"); getErrorString();' for o in options]
    lines += [f'loadModel(Modelica, {{"{MSL}"}}); getErrorString();'] if 'msl' in loads else []
    lines += [f'loadFile("{p}"); getErrorString();' for p in loads if p != 'msl']
    lines += [f'cd("{folder}");']
    lines += [f'buildModel({cls}, stopTime={stop:g}, {extra}outputFormat="{fmt}"); getErrorString();' for cls, stop, extra, fmt in builds]
    mos = folder / 'build.mos'
    mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    log = omc_run(omc, mos, folder)
    for cls, *_ in builds:
        if not (folder / cls).is_file():
            raise SystemExit(f'build failed: {name} {cls}\n{log[-2000:]}')
    return folder


def run_exe(folder, cls, flags, tag, fmt='csv'):
    """実行体を旗つきで 1 回動かす。(戻り値, ログ, 結果ファイル) を返す。"""
    result = folder / f'{tag}.{fmt}'
    result.unlink(missing_ok=True)
    cmd = [str(folder / cls), *flags, f'-r={result}', f'-outputFormat={fmt}']
    t0 = time.perf_counter()
    done = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, timeout=TIMEOUT)
    elapsed = time.perf_counter() - t0
    return done.returncode, done.stdout + done.stderr, result, elapsed


def last_row(path):
    with Path(path).open(newline='') as f:
        rows = list(csv.DictReader(f))
    return rows[-1] if rows else None


def override_warnings(log):
    """-override と -overrideFile の警告を短い印にする（出所は simulation_input_xml.c）。"""
    marks = []
    for name in re.findall(r'not possible to override the following quantity: (\S+)', log):
        marks.append(f'not_possible:{name}')
    for name in re.findall(r'override variable name not found in model: (\S+)', log):
        marks.append(f'not_found:{name}')
    for name in re.findall(r'You are overriding variable: (\S+)=', log):
        marks.append(f'again:{name}')
    for name in re.findall(r'You are overriding (\S+) with a small value or zero', log):
        marks.append(f'small:{name}')
    if 'could not open the file given to -overrideFile' in log:
        marks.append('file_missing')
    return ';'.join(marks)


def number(x):
    return f'{float(x):.6g}'


# ---- L3-1: -override / -overrideFile ---------------------------------------------------------------------------------

PROBE_COLUMNS = ('y_a', 'y_b', 'y_e', 'y_f', 'y_g', 'y_n', 'y_size', 'y_if', 'y_expr')
PROBE_CASES = (
    ('none', ()),
    ('a', ('-override=a=5',)),
    ('b', ('-override=b=9',)),
    ('g', ('-override=g=1',)),
    ('f', ('-override=f=6',)),
    ('e', ('-override=e=8',)),
    ('n', ('-override=n=3',)),
    ('useA', ('-override=useA=false',)),
    ('unknown', ('-override=nonsense=1',)),
    ('stoptime', ('-override=stopTime=0.5',)),
    ('text', ('-override=a=abc',)),
    ('twice', ('-override=a=5,a=6',)),
    ('file', ('-overrideFile=ov.txt',)),
    ('both', ('-override=a=5', '-overrideFile=ov.txt')),
    ('missing_file', ('-overrideFile=missing.txt',)),
)


def probe_part(folder):
    (folder / 'ov.txt').write_text('a=4\ng=3\n', encoding='utf-8')
    rows = []
    for case, flags in PROBE_CASES:
        rc, log, res, _ = run_exe(folder, f'{PKG}.OverrideProbe', ['-lv=LOG_SOLVER', *flags], f'probe_{case}')
        row = {'case': case, 'flags': ' '.join(flags), 'rc': rc, 'warnings': override_warnings(log)}
        last = last_row(res) if res.is_file() else None
        if last:
            row.update({k: number(last[k]) for k in PROBE_COLUMNS})
        rows.append(row)
    write_csv(OUT / 'override_probe.csv', ('case', 'flags', 'rc', 'warnings') + PROBE_COLUMNS, rows)
    # 状態の初期値は -override で変えられる（Room1R1C の T）。実験の設定（終了時刻・刻み）は名前が無いと警告される
    return rows


def sweep_part(folder):
    rows, times = [], []
    for r in GRID_R:
        for cap in GRID_CAP:
            rc, log, res, elapsed = run_exe(folder, f'{PKG}.RoomMPC', [f'-override=R={r:g},cap={cap:g}'], f'sweep_{r:g}_{cap:g}')
            times.append(elapsed)
            row = {'r': f'{r:.1f}', 'cap': f'{cap:.1f}', 'rc': rc}
            last = last_row(res) if res.is_file() else None
            if rc == 0 and last:
                row.update({'status': 'ok', 'energy_kwh': f'{float(last["energy"]):.6f}', 'deviation_kh': f'{float(last["dev"]):.6f}',
                            'message': override_warnings(log)})
            else:
                m = re.search(r'--> "([^"]+)"', log)
                row.update({'status': 'error', 'message': m.group(1) if m else f'rc={rc}'})
            rows.append(row)
    write_csv(OUT / 'sweep_grid.csv', ('r', 'cap', 'rc', 'status', 'energy_kwh', 'deviation_kh', 'message'), rows)
    ok = [t for t, r in zip(times, rows) if r['status'] == 'ok']
    print(f'sweep: {len(rows)} runs, {len(ok)} ok; per run (process wall time) median {statistics.median(ok) * 1000:.1f} ms, '
          f'max {max(ok) * 1000:.1f} ms (not stored)')
    return rows


# ---- L3-3: sensitivities ---------------------------------------------------------------------------------------------

def read_mat(path):
    """OpenModelica の MAT v4 の結果（Aclass・name・description・dataInfo・data_1・data_2）から、名前 -> 最後の値と全時刻の列を返す。"""
    b = Path(path).read_bytes()
    pos, mats = 0, {}
    while pos < len(b):
        typ, mr, nc, _imag, namlen = struct.unpack_from('<5i', b, pos)
        pos += 20
        name = b[pos:pos + namlen - 1].decode()
        pos += namlen
        size = {0: 8, 1: 4, 2: 4, 3: 2, 4: 2, 5: 1}[(typ // 10) % 10]
        mats[name] = (mr, nc, b[pos:pos + mr * nc * size])
        pos += mr * nc * size
    mr, nc, raw = mats['name']
    names = [raw[j * mr:(j + 1) * mr].decode().strip('\x00 ') for j in range(nc)]
    imr, inc, iraw = mats['dataInfo']
    info = struct.unpack(f'<{imr * inc}i', iraw)      # dataInfo は 4 行 × 変数の数。(表の番号, 列, ...)
    mr1, nc1, raw1 = mats['data_1']
    d1 = struct.unpack(f'<{mr1 * nc1}d', raw1)         # 定数: 行 = 表の列、列 = 2 点（始め・終わり）
    mr2, nc2, raw2 = mats['data_2']
    d2 = struct.unpack(f'<{mr2 * nc2}d', raw2)         # 時間変化: 1 時刻 = mr2 個の連続した値
    series = {}
    for j, name in enumerate(names):
        table, col = info[4 * j], abs(info[4 * j + 1])
        sign = -1.0 if info[4 * j + 1] < 0 else 1.0          # 負の列は符号を反転した別名
        if table == 1:
            series[name] = [sign * d1[col - 1]] * nc2
        else:
            series[name] = [sign * d2[k * mr2 + col - 1] for k in range(nc2)]
    return series


def closed_form(t, name, c=ident.C, g=ident.G, q=ident.Q):
    """T(t) = TOut + (T0 - TOut) e^{-x} + (Q/G)(1 - e^{-x}) の偏微分（T0 は固定）。x = t G / C。"""
    x = t * g / c
    e = math.exp(-x)
    return {'C': -(q / g) * x * e / c, 'G': -(q / g ** 2) * (1 - e - x * e), 'Q': (1 - e) / g, 'TOut': 1 - e}[name]


def sens_part(plain, sens, probe_sens):
    ida_rows = []
    for tol in SENS_TOLS:
        rc, log, res, _ = run_exe(sens, f'{PKG}.Room1R1C', ['-s=ida', '-idaSensitivity', f'-tolerance={tol}'], f'sens_{tol}', fmt='mat')
        if rc != 0:
            raise SystemExit(f'sensitivity run failed: {tol}\n{log[-1500:]}')
        s = read_mat(res)
        for p in ('C', 'G', 'Q', 'TOut'):
            v = s[f'$Sensitivities.{p}.T'][-1]
            ref = closed_form(SENS_T, p)
            ida_rows.append({'tolerance': tol, 'parameter': p, 'ida': f'{v:.8e}', 'closed_form': f'{ref:.8e}',
                             'rel_error': f'{abs(v - ref) / abs(ref):.3g}'})
    write_csv(OUT / 'sens_ida.csv', ('tolerance', 'parameter', 'ida', 'closed_form', 'rel_error'), ida_rows)

    fd_rows = []
    base = {'C': ident.C, 'G': ident.G}

    def temp(tol, **over):
        flags = ['-s=ida', f'-tolerance={tol}', '-override=' + ','.join(f'{k}={v!r}' for k, v in over.items())]
        rc, log, res, _ = run_exe(plain, f'{PKG}.Room1R1C', flags, 'fd')
        if rc != 0:
            raise SystemExit(f'fd run failed: {over}\n{log[-1500:]}')
        return float(last_row(res)['T'])

    for tol in ('1e-6', '1e-10'):
        for p in ('G', 'C'):
            ref = closed_form(SENS_T, p)
            for h in FD_STEPS:
                hi = temp(tol, **{p: base[p] * (1 + h)})
                lo = temp(tol, **{p: base[p] * (1 - h)})
                fd = (hi - lo) / (2 * base[p] * h)
                fd_rows.append({'tolerance': tol, 'parameter': p, 'h': f'{h:g}', 'fd_central': f'{fd:.8e}',
                                'closed_form': f'{ref:.8e}', 'rel_error': f'{abs(fd - ref) / abs(ref):.3g}'})
    write_csv(OUT / 'sens_fd.csv', ('tolerance', 'parameter', 'h', 'fd_central', 'closed_form', 'rel_error'), fd_rows)

    traps = []
    # 1. -s=dassl に -idaSensitivity を付ける
    rc, log, res, _ = run_exe(sens, f'{PKG}.Room1R1C', ['-s=dassl', '-idaSensitivity'], 'trap_dassl', fmt='mat')
    s = read_mat(res)
    traps.append({'case': 'dassl_with_idaSensitivity', 'rc': rc, 'result': 'ran; $Sensitivities values: ' + ' '.join(
        f'{p}={s[f"$Sensitivities.{p}.T"][-1]:g}' for p in ('C', 'G', 'Q', 'TOut'))})
    # 2. -s=ida だけで -idaSensitivity なし
    rc, log, res, _ = run_exe(sens, f'{PKG}.Room1R1C', ['-s=ida'], 'trap_noflag', fmt='mat')
    s = read_mat(res)
    traps.append({'case': 'ida_without_idaSensitivity', 'rc': rc, 'result': 'ran; sensitivity variables in the result: ' + str(
        sum(1 for n in s if n.startswith('$Sensitivities')))})
    # 2b. 感度つきで csv 形式の結果にする
    rc, log, res, _ = run_exe(sens, f'{PKG}.Room1R1C', ['-s=ida', '-idaSensitivity'], 'trap_csv', fmt='csv')
    header = res.read_text().splitlines()[0] if res.is_file() else ''
    traps.append({'case': 'csv_output_with_sensitivities', 'rc': rc, 'result': f'ran; columns in the csv: {header.count(",") + 1}; sensitivity columns: {header.count("Sensitivities")}'})
    # 3. コンパイルに --calculateSensitivities を付けずに実行体で -idaSensitivity
    rc, log, res, _ = run_exe(plain, f'{PKG}.Room1R1C', ['-s=ida', '-idaSensitivity'], 'trap_nocompile', fmt='mat')
    m = re.search(r'(##IDA##[^\n]*)', log)
    try:
        read_mat(res)
        file_state = 'complete'
    except (KeyError, FileNotFoundError):
        file_state = 'incomplete (no data_2)' if res.is_file() else 'missing'
    traps.append({'case': 'built_without_calculateSensitivities', 'rc': rc,
                  'result': (('failed: ' + m.group(1)) if m else 'ran') + '; result file: ' + file_state})
    # 4. 感度が付くパラメータ（OverrideProbe: a と g だけ）
    rc, log, res, _ = run_exe(probe_sens, f'{PKG}.OverrideProbe', ['-s=ida', '-idaSensitivity'], 'trap_probe', fmt='mat')
    s = read_mat(res)
    names = sorted({n.split('.')[1] for n in s if n.startswith('$Sensitivities.')})
    traps.append({'case': 'probe_parameters_with_sensitivities', 'rc': rc, 'result': 'parameters: ' + ' '.join(names)})
    # 依存パラメータ b = 3 a の y_b への感度は a の感度に含まれる（a だけ）
    traps.append({'case': 'probe_dependent_follows', 'rc': rc,
                  'result': f'd y_b / d a at 1 s = {s["$Sensitivities.a.y_b"][-1]:.6g}; d y_a / d a = {s["$Sensitivities.a.y_a"][-1]:.6g}'})
    # 5. 手引きの例（Lotka-Volterra、DAE の形）。StopTime は手引きの既定の 1 s
    rc, log, res, _ = run_exe(sens, f'{PKG}.LotkaVolterra', ['-s=ida', '-idaSensitivity'], 'manual_lv', fmt='mat')
    s = read_mat(res)
    sens_names = sorted(n for n in s if n.startswith('$Sensitivities.'))
    nonzero = sum(1 for n in sens_names if any(abs(v) > 0 for v in s[n]))
    traps.append({'case': 'manual_lotkavolterra', 'rc': rc, 'result': f'sensitivity variables: {len(sens_names)}; with a nonzero value: {nonzero}'})
    write_csv(OUT / 'sens_traps.csv', ('case', 'rc', 'result'), traps)
    return ida_rows, fd_rows, traps


# ---- L3-4: optimize --------------------------------------------------------------------------------------------------

def ipopt_facts(log):
    exit_line = re.search(r'EXIT: ([^\n]+)', log)
    iters = re.search(r'Number of Iterations\.*: (\d+)', log)
    obj = re.search(r'Objective\.*:\s+(\S+)\s+(\S+)', log)
    version = re.search(r'This is Ipopt version (\S+), running with linear solver (\S+ \S+)', log)
    return {'exit': exit_line.group(1).strip() if exit_line else '', 'iterations': iters.group(1) if iters else '',
            'objective': f'{float(obj.group(2)):.6e}' if obj else '', 'ipopt': f'{version.group(1)} {version.group(2).rstrip(".")}' if version else ''}


def batch_x2(u, dt):
    """回分反応器を暗黙 Euler（各区間の右端の u）で解いた x2(終了)。omc の optimizerNP=1（Radau IIA 1 段）と同じ離散化。"""
    x1, x2 = 1.0, 0.0
    for uk in u:
        x1 = x1 / (1 + dt * (uk + uk * uk / 2))
        x2 += dt * uk * x1
    return x2


def batch_reference(n=16, umax=5.0):
    """x2 を最大にする u_1..u_n（0〜umax）を、射影勾配法（中心差分の勾配、直線探索つき）で求める。"""
    dt = 1.0 / n

    def grad(u):
        out = []
        for k in range(n):
            a, b = list(u), list(u)
            a[k] += 1e-6
            b[k] -= 1e-6
            out.append((batch_x2(a, dt) - batch_x2(b, dt)) / 2e-6)
        return out

    u, fu, step = [1.0] * n, batch_x2([1.0] * n, dt), 1.0
    for _ in range(20000):
        g = grad(u)
        while True:
            v = [min(umax, max(0.0, x + step * gi)) for x, gi in zip(u, g)]
            fv = batch_x2(v, dt)
            if fv >= fu - 1e-18:
                break
            step *= 0.5
            if step < 1e-14:
                return u, fu
        move = max(abs(a - b) for a, b in zip(u, v))
        u, fu, step = v, fv, step * 1.5
        if move < 1e-12:
            break
    return u, fu


ROOM = {'R': 3.0, 'C': 3.0, 'w': 0.002, 'sp': 21.0, 'T0': 19.0, 'cap': 6.0, 'n': 96, 'hours': 24.0}


def room_reference():
    """RoomOCP の離散化（暗黙 Euler、区間の右端の q）での最小の q_1..q_96 と J。加速つき射影勾配法（FISTA）。"""
    p = ROOM
    n, dt = p['n'], p['hours'] / p['n']
    a = 1 / (1 + dt / (p['R'] * p['C']))
    g = a * dt / p['C']
    tout = [5 + 4 * math.sin(2 * math.pi * (k * dt - 8) / 24) for k in range(1, n + 1)]

    def traj(q):
        t, out = p['T0'], []
        for k in range(n):
            t = a * (t + dt / p['C'] * (tout[k] / p['R'] + 0.6 + q[k]))
            out.append(t)
        return out

    def cost(q):
        return dt * sum((t - p['sp']) ** 2 + p['w'] * x * x for t, x in zip(traj(q), q))

    def grad(q):
        t, s, out = traj(q), 0.0, [0.0] * n
        for k in reversed(range(n)):
            s = 2 * (t[k] - p['sp']) * g + a * s
            out[k] = dt * (2 * p['w'] * q[k] + s)
        return out

    lip = 2 * dt * (p['w'] + g * g / (1 - a) ** 2)
    q, y, tk = [1.0] * n, [1.0] * n, 1.0
    for _ in range(200000):
        gr = grad(y)
        qn = [min(p['cap'], max(0.0, yi - gi / lip)) for yi, gi in zip(y, gr)]
        tn = (1 + math.sqrt(1 + 4 * tk * tk)) / 2
        y = [x + (tk - 1) / tn * (x - xo) for x, xo in zip(qn, q)]
        move = max(abs(x - xo) for x, xo in zip(qn, q))
        q, tk = qn, tn
        if move < 1e-12:
            break
    return q, cost(q), cost([1.0] * n), cost([p['cap']] * n), traj(q)


def optimize_part(omc, tmp):
    mods = [str(SRC / 'OptimalControl.mo')]
    ocp = build(omc, tmp, 'ocp', mods, ['-g=Optimica'], [
        ('OptimalControl.BatchReactorClass', 1, 'method="optimization", numberOfIntervals=16, tolerance=1e-8, ', 'mat'),
        ('OptimalControl.BatchReactorMin', 1, 'method="optimization", numberOfIntervals=16, tolerance=1e-8, ', 'mat'),
        ('OptimalControl.BatchReactorMayer', 1, 'method="optimization", numberOfIntervals=16, tolerance=1e-8, ', 'mat'),
        ('OptimalControl.RoomOCP', 24, 'method="optimization", numberOfIntervals=96, tolerance=1e-8, ', 'mat'),
        ('OptimalControl.RoomJClass', 24, 'method="optimization", numberOfIntervals=96, tolerance=1e-8, ', 'mat')])
    rows, series = [], {}
    cases = (
        ('batch_class', 'BatchReactorClass', 'x2', 3), ('batch_class', 'BatchReactorClass', 'x2', 1),
        ('batch_class_min', 'BatchReactorMin', 'x2', 3), ('batch_class_min', 'BatchReactorMin', 'x2', 1),
        ('batch_mayer', 'BatchReactorMayer', 'x2', 3), ('batch_mayer', 'BatchReactorMayer', 'x2', 1),
        ('room_class', 'RoomJClass', 'J', 1), ('room_mayer', 'RoomOCP', None, 1), ('room_mayer', 'RoomOCP', None, 3))
    for label, cls, var, np_ in cases:
        rc, log, res, elapsed = run_exe(ocp, f'OptimalControl.{cls}', ['-s=optimization', f'-optimizerNP={np_}', '-lv=LOG_IPOPT'], f'{cls}_np{np_}', fmt='mat')
        facts = ipopt_facts(log)
        s = read_mat(res) if res.is_file() else {}
        ctrl = 'u' if cls.startswith('Batch') else 'q'
        qs = s.get(ctrl, [])
        if var:
            value = s[var][-1]
        else:  # 注釈の形は J の状態が無い。T は J を含まないので、解いた q から参照の計算で J を出す（下）
            value = None
        rows.append({'case': label, 'class': cls, 'np': np_, 'rc': rc, 'ipopt_exit': facts['exit'], 'iterations': facts['iterations'],
                     'ipopt_objective': facts['objective'], 'value': '' if value is None else f'{value:.10g}',
                     'control_min': f'{min(qs[1:]):.6g}' if len(qs) > 1 else '', 'control_max': f'{max(qs[1:]):.6g}' if len(qs) > 1 else '',
                     'ipopt': facts['ipopt']})
        series[(cls, np_)] = (s, ctrl)
        print(f'optimize {cls} np={np_}: rc={rc} {facts["exit"]} it={facts["iterations"]} obj={facts["objective"]} value={value} ({elapsed:.2f} s, not stored)')
    # 参照
    ub, xb = batch_reference()
    qr, jr, j1, jc, tr = room_reference()
    dt = 1 / 16
    ref = [
        {'item': 'batch const u=1 (implicit Euler, 16 intervals)', 'value': f'{batch_x2([1.0] * 16, dt):.10g}'},
        {'item': 'batch const u=1 (continuous, closed form)', 'value': f'{1 / 1.5 * (1 - math.exp(-1.5)):.10g}'},
        {'item': 'batch optimum (implicit Euler, 16 intervals)', 'value': f'{xb:.10g}'},
        {'item': 'room J, q = 1 kW for 24 h (implicit Euler, 96 intervals)', 'value': f'{j1:.10g}'},
        {'item': 'room J, q = 6 kW for 24 h (implicit Euler, 96 intervals)', 'value': f'{jc:.10g}'},
        {'item': 'room J optimum (implicit Euler, 96 intervals)', 'value': f'{jr:.10g}'},
    ]
    # omc の最適解を同じ離散化の J で評価し直す（omc の q を参照の計算に入れる）
    s, _ = series[('RoomOCP', 1)]
    q_omc = s['q'][1:]
    ref.append({'item': 'room J of the omc q (np=1), re-evaluated', 'value': f'{room_cost(q_omc):.10g}'})
    s3, _ = series[('RoomOCP', 3)]
    write_csv(OUT / 'opt_reference.csv', ('item', 'value'), ref)
    write_csv(OUT / 'opt_runs.csv', ('case', 'class', 'np', 'rc', 'ipopt_exit', 'iterations', 'ipopt_objective', 'value', 'control_min', 'control_max', 'ipopt'), rows)
    sb, _ = series[('BatchReactorMayer', 1)]
    write_csv(OUT / 'opt_batch_u.csv', ('k', 'u_omc', 'u_python'),
              [{'k': k + 1, 'u_omc': f'{sb["u"][k + 1]:.8g}', 'u_python': f'{ub[k]:.8g}'} for k in range(16)])
    times = s['time'][1:]
    write_csv(OUT / 'opt_room_q.csv', ('time_h', 'q_omc_np1', 'q_python', 'T_python'),
              [{'time_h': f'{times[k]:.2f}', 'q_omc_np1': f'{q_omc[k]:.8g}', 'q_python': f'{qr[k]:.8g}', 'T_python': f'{tr[k]:.6g}'} for k in range(96)])
    # S131 が見つけた assert: Optimica なしでコンパイルした実行体で -s=optimization
    return rows, ref, ocp


def room_cost(q):
    p = ROOM
    n, dt = p['n'], p['hours'] / p['n']
    a = 1 / (1 + dt / (p['R'] * p['C']))
    t, total = p['T0'], 0.0
    for k in range(n):
        tout = 5 + 4 * math.sin(2 * math.pi * ((k + 1) * dt - 8) / 24)
        t = a * (t + dt / p['C'] * (tout / p['R'] + 0.6 + q[k]))
        total += dt * ((t - p['sp']) ** 2 + p['w'] * q[k] ** 2)
    return total


def no_optimica_part(plain):
    rc, log, res, _ = run_exe(plain, f'{PKG}.Room1R1C', ['-s=optimization'], 'noopt')
    m = re.search(r'(The model was not compiled with[^\n]*)', log)
    return {'case': 'no_optimica', 'rc': rc, 'message': m.group(1).strip() if m else ''}


def load_without_optimica(omc, tmp):
    """-g=Optimica なしで optimization クラスのあるファイルを読む（読めないはず）。"""
    folder = Path(tmp) / 'noflag'
    folder.mkdir()
    mos = folder / 'load.mos'
    mos.write_text(f'r := loadFile("{SRC / "OptimalControl.mo"}"); getErrorString();\nr;\n', encoding='utf-8')
    log = omc_run(omc, mos, folder)
    m = re.search(r'Error: ([^\n]*)', log)
    return {'case': 'load_without_optimica_flag', 'rc': 'false' if re.search(r'^false$', log, re.M) else 'true', 'message': m.group(1).strip() if m else ''}


def main():
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found', file=sys.stderr)
        return 1
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    model = str(SRC / 'OptimizationExperiments.mo')
    with tempfile.TemporaryDirectory() as tmp:
        t0 = time.perf_counter()
        plain = build(omc, tmp, 'plain', ['msl', model], [], [
            (f'{PKG}.RoomMPC', 86400, '', 'csv'), (f'{PKG}.OverrideProbe', 1, '', 'csv'), (f'{PKG}.Room1R1C', 10000, '', 'csv')])
        build_seconds = time.perf_counter() - t0
        sens = build(omc, tmp, 'sens', ['msl', model], ['--calculateSensitivities'], [(f'{PKG}.Room1R1C', 10000, 'method="ida", ', 'mat'),
                                                                                    (f'{PKG}.OverrideProbe', 1, 'method="ida", ', 'mat'),
                                                                                    (f'{PKG}.LotkaVolterra', 1, 'method="ida", ', 'mat')])
        print(f'build of 3 models in one omc call: {build_seconds:.1f} s (not stored)')
        probe_part(plain)
        sweep_part(plain)
        sens_part(plain, sens, sens)
        opt_rows, ref, ocp = optimize_part(omc, tmp)
        failure = no_optimica_part(plain)
        write_csv(OUT / 'opt_no_optimica.csv', ('case', 'rc', 'message'), [failure, load_without_optimica(omc, tmp)])
        ipopt = next((r['ipopt'] for r in opt_rows if r['ipopt']), '')
    prov = {'omc': version, 'msl': MSL, 'date': datetime.date.today().isoformat(), 'ipopt': ipopt,
            'command': 'python3 src/Modelica/optimization-experiments/refresh_optimization_om.py',
            'models': {'sweep': f'{PKG}.RoomMPC', 'probe': f'{PKG}.OverrideProbe', 'sensitivity': f'{PKG}.Room1R1C',
                       'optimize': 'OptimalControl.{BatchReactorClass,BatchReactorMin,BatchReactorMayer,RoomOCP,RoomJClass}'},
            'timing': 'wall times are not stored (they change from run to run)'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2) + '\n', encoding='utf-8')
    print(f'wrote data/optimization-om ({version}, MSL {MSL}, Ipopt {ipopt})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
