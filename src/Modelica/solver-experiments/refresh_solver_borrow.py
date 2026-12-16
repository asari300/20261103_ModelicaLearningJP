#!/usr/bin/env python3
"""手元の omc で書き出した FMU の式を、この教材の自作の積分器と FMPy の CVode に解かせた結果を data/solver-borrow/ に書き直す（S141、L3-9）。

使い方（リポジトリ直下。FMPy 0.3.26 と numpy の入った Python で）:
    <python> src/Modelica/solver-experiments/refresh_solver_borrow.py [--parts rhs,events,cvode,cs]
- rhs: ThermalPlant の ME の FMU の導関数（fmi2GetDerivatives）を右辺 f(t, x) として、src/Python/solvers/ の Euler・RK4・Dormand-Prince・後退 Euler に渡す。FMPy の CVode と、式から書いた右辺とも比べる
- events: RoomControl の ME の FMU を、イベントの処理を持たない自作の RK4 と、刻みの終わりで事象指標を見る自作の RK4 で解く
- cvode: RoomControl の ME の FMU を FMPy の CVode で解き、イベントの後に CVode を初期化し直すかどうか（FMPy の版、最大刻み）で切替の数がどう変わるかを見る。
  FMPy の版ごとに 1 回ずつ実行し（0.3.26 と 0.3.32）、実行した版の行だけを書き換える。0.3.30 以降は FMPy 自身が毎回初期化し直す
- cs: OpenModelica の CS の FMU（CVODE）の fmi2DoStep が、入力の変化で CVODE を初期化し直さない件（S016・S017）。FMU に同梱のソースの 1 行を書き換えて
  cmake で再ビルドした FMU と比べる（cmake と C コンパイラが要る。無ければ飛ばす）
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_solver_borrow.py）は CSV から作り、omc も FMPy も要らない
- FMU とビルド物は一時フォルダに置き、コミットしない。書くのは data/solver-borrow/ の CSV と provenance.json だけ。実行時間は書かない
- ライブラリ（FMPy）は書き換えない。CVode の初期化は、実行中に fmpy.sundials.CVodeSolver を包んで足す
"""
import argparse
import csv
import datetime
import json
import math
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Modelica/solver-experiments'))
sys.path.insert(0, str(ROOT / 'src/Python/solvers'))
sys.path.insert(0, str(ROOT / 'src/Python/controls'))
import adaptive  # noqa: E402
import implicit  # noqa: E402
import refresh_solver_om as om  # noqa: E402
import rk  # noqa: E402

room = om.room
OUT = ROOT / 'data/solver-borrow'
STEPS = (30.0, 10.0, 3.0, 1.0)
TOLERANCES = adaptive.TOLERANCES          # (rtol, atol)
CVODE_TOLS = (1e-3, 1e-6, 1e-8)
STOP = 600.0
C, G, T_ENV, Q, T0 = om.FMU_CASE
T_EQ = T_ENV + Q / G
COLUMNS = {
    'rhs_borrow.csv': ('integrator', 'setting', 'steps', 'f_calls', 'max_error_K', 'max_error_formula_rhs_K'),
    'events_borrow.csv': ('variant', 'step_s', 'switches', 'exact_switches', 'final_T_K', 'max_switch_time_error_s'),
    'cvode_events.csv': ('fmpy', 'variant', 'max_step_s', 'switches', 'exact_switches'),
    'cs_reinit.csv': ('fmu', 'closed_loop_max_diff_K', 'step5_diff_K', 'step6_diff_K', 'step7_diff_K', 'step20_diff_K'),
}
PATCH_OLD = 'if (solverInfo->didEventStep || !cvodeData->isInitialized)    // TODO Save if we have had an event'
PATCH_NEW = 'if (1 /* reinitialise at every fmi2DoStep */ || solverInfo->didEventStep || !cvodeData->isInitialized)'


def write_csv(name, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLUMNS[name])
        w.writerows([r.get(c, '') for c in COLUMNS[name]] for r in rows)


def read_csv(name):
    path = OUT / name
    return list(csv.DictReader(path.open(newline=''))) if path.is_file() else []


def exact(t):
    return T_EQ + (T0 - T_EQ) * math.exp(-t * G / C)


def formula_rhs(t, y):
    return (G * (T_ENV - y) + Q) / C


# ---- FMU を右辺関数にする（fmi2 の低水準の API） --------------------------------------------------------------------

class MEModel:
    """Model Exchange の FMU を 1 つ開き、f(t, x) とイベントの操作を渡す。"""

    def __init__(self, path, reals=()):
        from fmpy import extract, read_model_description
        from fmpy.fmi2 import FMU2Model, fmi2Real
        md = read_model_description(str(path))
        self.dir = extract(str(path))
        self.nx, self.nz = md.numberOfContinuousStates, md.numberOfEventIndicators
        self.vr = {v.name: v.valueReference for v in md.modelVariables}
        self.x, self.dx, self.z = (fmi2Real * max(self.nx, 1))(), (fmi2Real * max(self.nx, 1))(), (fmi2Real * max(self.nz, 1))()
        self.calls = 0
        self.fmu = FMU2Model(guid=md.guid, unzipDirectory=self.dir, modelIdentifier=md.modelExchange.modelIdentifier, instanceName='borrow')
        self.fmu.instantiate()
        self.fmu.setupExperiment(startTime=0.0)
        self.fmu.enterInitializationMode()
        if reals:
            self.fmu.setReal([self.vr[n] for n, _ in reals], [v for _, v in reals])
        self.fmu.exitInitializationMode()
        self.events()
        self.fmu.enterContinuousTimeMode()
        self.fmu.getContinuousStates(self.x, self.nx)

    def events(self):
        """fmi2NewDiscreteStates を、続けて要らなくなるまで呼ぶ。"""
        more = True
        while more:
            more = self.fmu.newDiscreteStates()[0]

    def state(self):
        self.fmu.getContinuousStates(self.x, self.nx)
        return self.x[0]

    def rhs(self, t, y):
        """スカラーの状態（nx = 1）の右辺。自作の積分器が呼ぶ。"""
        self.calls += 1
        self.fmu.setTime(t)
        self.x[0] = y
        self.fmu.setContinuousStates(self.x, self.nx)
        self.fmu.getDerivatives(self.dx, self.nx)
        return self.dx[0]

    def indicators(self):
        self.fmu.getEventIndicators(self.z, self.nz)
        return [self.z[i] for i in range(self.nz)]

    def close(self):
        try:
            self.fmu.terminate()
        finally:
            self.fmu.freeInstance()
            shutil.rmtree(self.dir, ignore_errors=True)


# ---- rhs: ThermalPlant の ME の FMU の右辺を借りる ------------------------------------------------------------------

def be_run(f, y0, stop, h):
    """固定刻みの後退 Euler。1 刻みごとに Newton 反復（ヤコビアンは差分で 1 回作る）。implicit.py の fd_jacobian_dense・dense_factor・dense_solve を呼ぶ。
    f は f(t, y) のスカラー。戻りは [(t, y)]。"""
    n, rows, y = round(stop / h), [(0.0, y0)], y0
    for i in range(n):
        t1 = (i + 1) * h

        def fvec(v, t1=t1):
            return [f(t1, v[0])]
        yk = [y]
        jac, _ = implicit.fd_jacobian_dense(fvec, yk)
        lu, _ = implicit.dense_factor([[1.0 - h * jac[0][0]]])
        for _ in range(5):
            g = yk[0] - y - h * fvec(yk)[0]
            if abs(g) < 1e-13:
                break
            dy, _ = implicit.dense_solve(lu, [g])
            yk = [yk[0] - dy[0]]
        y = yk[0]
        rows.append((t1, y))
    return rows


def run_integrators(f, counter):
    """(積分器, 設定, 刻み数, 評価回数, 最大誤差) の行。f(t, y) を counter() で数える。"""
    out = []

    def grid_error(rows):
        return max(abs(y - exact(t)) for t, y in rows)

    for name, table in (('Euler', rk.EULER), ('RK4', rk.RK4)):
        for h in STEPS:
            before = counter()
            rows = rk.integrate(table, f, T0, STOP, h)
            out.append((name, f'h = {h:g} s', len(rows) - 1, counter() - before, grid_error(rows)))
    for rtol, atol in TOLERANCES:
        before = counter()
        attempts, _ = adaptive.integrate(f, T0, STOP, rtol, atol, 10.0)
        accepted = [a for a in attempts if a['accepted']]
        err = max(abs(a['y5'] - exact(a['t'] + a['h'])) for a in accepted)
        out.append(('Dormand-Prince 5(4)', f'rtol = {rtol:g}, atol = {atol:g}', len(accepted), counter() - before, err))
    for h in STEPS:
        before = counter()
        rows = be_run(f, T0, STOP, h)
        out.append(('Backward Euler', f'h = {h:g} s', len(rows) - 1, counter() - before, grid_error(rows)))
    return out


def part_rhs(simulate_fmu, np, fmu_path):
    model = MEModel(fmu_path, reals=(('TEnv', T_ENV), ('Q', Q)))
    try:
        fmu_rows = run_integrators(model.rhs, lambda: model.calls)
    finally:
        model.close()
    cnt = [0]

    def counted(t, y):
        cnt[0] += 1
        return formula_rhs(t, y)
    formula_rows = run_integrators(counted, lambda: cnt[0])
    rows = []
    for a, b in zip(fmu_rows, formula_rows):
        assert a[:4] == b[:4], (a, b)
        rows.append({'integrator': a[0], 'setting': a[1], 'steps': a[2], 'f_calls': a[3], 'max_error_K': f'{a[4]:.4g}', 'max_error_formula_rhs_K': f'{b[4]:.4g}'})
    inputs = np.array([(0.0, T_ENV, Q), (STOP, T_ENV, Q)], dtype=[('time', float), ('TEnv', float), ('Q', float)])
    for tol in CVODE_TOLS:
        r = simulate_fmu(str(fmu_path), stop_time=STOP, solver='CVode', output_interval=10.0, input=inputs, output=['T'], relative_tolerance=tol)
        err = max(abs(T - exact(t)) for t, T in zip(r['time'], r['T']))
        rows.append({'integrator': 'FMPy CVode (ME)', 'setting': f'relative_tolerance = {tol:g}', 'steps': '', 'f_calls': '', 'max_error_K': f'{err:.4g}', 'max_error_formula_rhs_K': ''})
    write_csv('rhs_borrow.csv', rows)


# ---- events: 借りた積分器にイベントの処理が無いと ---------------------------------------------------------------------

def run_room(path, h, handle_events):
    """RoomControl の ME の FMU を RK4（rk.step）で 86400 s 解く。handle_events なら、刻みの終わりで事象指標の符号を見てイベントを処理する。
    戻りは (切替の時刻の一覧, 最後の温度)。"""
    model = MEModel(path)
    switches = []
    try:
        hv = model.vr['heater']
        heater = model.fmu.getBoolean([hv])[0]
        z_prev = model.indicators()
        t, y = 0.0, model.state()
        for i in range(round(room.STOP / h)):
            y = rk.step(rk.RK4, model.rhs, t, y, h)
            t = (i + 1) * h
            if handle_events:
                model.fmu.setTime(t)
                model.x[0] = y
                model.fmu.setContinuousStates(model.x, model.nx)
                model.fmu.completedIntegratorStep()
                z = model.indicators()
                if any((a > 0) != (b > 0) for a, b in zip(z, z_prev)):
                    model.fmu.enterEventMode()
                    model.events()
                    model.fmu.enterContinuousTimeMode()
                    now = model.fmu.getBoolean([hv])[0]
                    if now != heater:
                        switches.append(t)
                        heater = now
                    z = model.indicators()
                z_prev = z
        return switches, y
    finally:
        model.close()


def part_events(folder):
    exact_times = [seg[2] for seg in room.segments()[:-1]]
    rows = []
    for variant, h, handle in (('RK4, no event handling', 10.0, False), ('RK4, event indicators checked at the end of each step', 10.0, True),
                               ('RK4, event indicators checked at the end of each step', 1.0, True)):
        times, final = run_room(folder / 'RoomControlME.fmu', h, handle)
        err = max((abs(a - b) for a, b in zip(times, exact_times)), default=0.0) if len(times) == len(exact_times) else None
        rows.append({'variant': variant, 'step_s': f'{h:g}', 'switches': len(times), 'exact_switches': len(exact_times), 'final_T_K': f'{final:.2f}',
                     'max_switch_time_error_s': '' if err is None or not handle else f'{err:.4g}'})
        print(f'events {variant} h={h}: switches={len(times)} final={final:.2f}')
    write_csv('events_borrow.csv', rows)


# ---- cvode: FMPy が CVode を初期化し直すか ---------------------------------------------------------------------------

def cvode_switches(simulate_fmu, path, max_step=None, reinit=False):
    import fmpy.sundials as sd
    original = sd.CVodeSolver

    class Wrapped(original):
        def __init__(self, *a, **kw):
            if max_step is not None:
                kw['maxStep'] = max_step
            super().__init__(*a, **kw)

        def step(self, t, t_next):
            event, roots, t_ret = super().step(t, t_next)
            if event and reinit:
                self.reset(t_ret)
            return event, roots, t_ret
    sd.CVodeSolver = Wrapped
    try:
        r = simulate_fmu(str(path), stop_time=room.STOP, solver='CVode', output_interval=60.0, output=['T', 'heater'], record_events=True)
    finally:
        sd.CVodeSolver = original
    h = r['heater']
    return sum(1 for a, b in zip(h, h[1:]) if a != b)


def part_cvode(fmpy, simulate_fmu, path):
    version = fmpy.__version__
    exact_n = len(room.segments()) - 1
    legacy = tuple(int(x) for x in version.split('.')[:3]) < (0, 3, 30)
    variants = [('stock', None, False)]
    if legacy:
        variants += [('maximum step 100 s', 100.0, False), ('maximum step 10 s', 10.0, False), ('CVode re-initialised after every state event', None, True)]
    rows = [r for r in read_csv('cvode_events.csv') if r['fmpy'] != version]
    for variant, max_step, reinit in variants:
        n = cvode_switches(simulate_fmu, path, max_step, reinit)
        rows.append({'fmpy': version, 'variant': variant, 'max_step_s': '' if max_step is None else f'{max_step:g}', 'switches': n, 'exact_switches': exact_n})
        print(f'cvode FMPy {version} {variant}: switches={n}')
    rows.sort(key=lambda r: [int(x) for x in r['fmpy'].split('.')])
    write_csv('cvode_events.csv', rows)
    return version


# ---- cs: 入力が変わっても CVODE を初期化し直さない CS の FMU ---------------------------------------------------------

def reinit_fmu(src, dst, tmp):
    """CS の CVODE の FMU の同梱ソースの 1 行を書き換え、cmake で .so を作り直した FMU を dst に書く。"""
    work = Path(tmp) / 'reinit'
    with zipfile.ZipFile(src) as z:
        z.extractall(work)
    path = work / 'sources/simulation/solver/cvode_solver.c'
    text = path.read_text()
    if text.count(PATCH_OLD) != 1:
        raise SystemExit('the line of cvode_solver_fmi_step to rewrite was not found (a different omc?)')
    path.write_text(text.replace(PATCH_OLD, PATCH_NEW))
    build = work / 'build'
    for cmd in (['cmake', '-S', str(work / 'sources'), '-B', str(build)], ['cmake', '--build', str(build), '-j2']):
        done = subprocess.run(cmd, capture_output=True, text=True)
        if done.returncode:
            raise SystemExit(f'{" ".join(cmd[:2])} failed\n{done.stdout[-1500:]}{done.stderr[-1500:]}')
    so = next(work.glob('binaries/linux64/*.so'))
    shutil.copyfile(next(build.glob(f'{so.stem}.so')), so)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        for p in sorted(work.rglob('*')):
            if p.is_file() and build not in p.parents:
                zo.write(p, p.relative_to(work).as_posix())


def part_cs(folder, tmp):
    from thermal_closed_loop import ThermalFMU, simulate_loop
    if shutil.which('cmake') is None or shutil.which('cc') is None:
        print('cmake or cc not found: the cs part is skipped and data/solver-borrow/cs_reinit.csv is not rewritten')
        return
    reinit_fmu(folder / 'ThermalPlantCVODE.fmu', folder / 'ThermalPlantCVODEReinit.fmu', tmp)
    names = (('ThermalNative', 'C-made FMU (exact for a held input)'), ('ThermalPlant', 'OpenModelica CS, default (forward Euler)'),
             ('ThermalPlantCVODE', 'OpenModelica CS, CVODE'), ('ThermalPlantCVODEReinit', 'OpenModelica CS, CVODE, re-initialised at every fmi2DoStep'))
    native = [r[3] for r in simulate_loop(folder / 'ThermalNative.fmu')]
    c, g, t_env, dt = 1000.0, 10.0, 283.15, 10.0
    a = -math.expm1(-dt * g / c)
    rows = []
    for stem, label in names:
        if stem == 'ThermalNative':
            loop_diff, steps = 0.0, {}
        else:
            loop_diff = max(abs(r[3] - n) for r, n in zip(simulate_loop(folder / f'{stem}.fmu'), native))
            with ThermalFMU(folder / f'{stem}.fmu', initial=291.15, stop=200) as plant:
                ex, diffs = 291.15, []
                for k in range(20):
                    q = 0.0 if k < 5 else 500.0
                    plant.step(k * dt, dt, t_env, q)
                    ex += (t_env + q / g - ex) * a
                    diffs.append(plant.temperature() - ex)
            steps = {5: diffs[4], 6: diffs[5], 7: diffs[6], 20: diffs[19]}
        rows.append({'fmu': label, 'closed_loop_max_diff_K': f'{loop_diff:.4g}', **{f'step{k}_diff_K': f'{v:.3g}' for k, v in steps.items()}})
        print(f'cs {label}: closed loop {loop_diff:.4g}')
    write_csv('cs_reinit.csv', rows)


# ---- 書き出し -------------------------------------------------------------------------------------------------------

def export(omc, tmp):
    folder = Path(tmp) / 'fmu'
    folder.mkdir()
    mos = folder / 'borrow.mos'
    mos.write_text('\n'.join([
        f'loadFile("{ROOT / "src/Modelica/ThermalPlant/ThermalPlant.mo"}"); getErrorString();',
        f'loadFile("{ROOT / "src/Modelica/ModelicaLearningJP/package.mo"}"); getErrorString();',
        f'cd("{folder}");',
        'buildModelFMU(ThermalPlant, version="2.0", fmuType="me", fileNamePrefix="ThermalPlantME"); getErrorString();',
        'buildModelFMU(ModelicaLearningJP.RoomControl, version="2.0", fmuType="me", fileNamePrefix="RoomControlME"); getErrorString();',
        'buildModelFMU(ThermalPlant, version="2.0", fmuType="cs"); getErrorString();',
        'setCommandLineOptions("--fmiFlags=s:cvode"); getErrorString();',
        'buildModelFMU(ThermalPlant, version="2.0", fmuType="cs", fileNamePrefix="ThermalPlantCVODE"); getErrorString();']) + '\n', encoding='utf-8')
    log = om.omc_run(omc, mos, folder)
    for name in ('ThermalPlantME', 'RoomControlME', 'ThermalPlant', 'ThermalPlantCVODE'):
        if not (folder / f'{name}.fmu').is_file():
            raise SystemExit(f'FMU build failed: {name}\n{log[-2000:]}')
    subprocess.run([sys.executable, str(ROOT / 'src/C/thermal-fmu/build.py'), str(folder / 'ThermalNative.fmu')], check=True, capture_output=True)
    return folder


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--parts', default='rhs,events,cvode,cs')
    parts = set(ap.parse_args().parts.split(','))
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found', file=sys.stderr)
        return 1
    try:
        import fmpy
        import numpy as np
        from fmpy import simulate_fmu
    except ImportError:
        print('FMPy (requirements-fmi.txt) is not installed', file=sys.stderr)
        return 1
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    seen = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = export(omc, tmp)
        if 'rhs' in parts:
            part_rhs(simulate_fmu, np, folder / 'ThermalPlantME.fmu')
        if 'events' in parts:
            part_events(folder)
        if 'cvode' in parts:
            seen.append(part_cvode(fmpy, simulate_fmu, folder / 'RoomControlME.fmu'))
        if 'cs' in parts:
            part_cs(folder, tmp)
    prov_path = OUT / 'provenance.json'
    old = json.loads(prov_path.read_text()) if prov_path.is_file() else {}
    runs = old.get('fmpy_runs', {})
    for v in seen or [fmpy.__version__]:
        runs[v] = sorted(parts)
    prov = {'omc': version, 'fmpy_runs': dict(sorted(runs.items())), 'numpy': np.__version__ if 'rhs' in parts else old.get('numpy', np.__version__), 'date': datetime.date.today().isoformat(),
            'command': '<python with FMPy> src/Modelica/solver-experiments/refresh_solver_borrow.py [--parts rhs,events,cvode,cs]',
            'models': {'ThermalPlant': 'src/Modelica/ThermalPlant/ThermalPlant.mo (C*der(T) = G*(TEnv - T) + Q, 600 s, analytic solution)',
                       'RoomControl': 'ModelicaLearningJP.RoomControl (86400 s, 127 switches in the exact solution)'},
            'cs_patch': {'file': 'sources/simulation/solver/cvode_solver.c (inside the CVODE CS FMU)', 'old': PATCH_OLD, 'new': PATCH_NEW},
            'timing': 'wall times are not stored'}
    prov_path.write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'wrote data/solver-borrow ({version}, FMPy {fmpy.__version__}, parts {sorted(parts)})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
