#!/usr/bin/env python3
"""OpenModelica の結果（src/Modelica/verify.mos が出す CSV と FMU）を解析解・方程式版と比べる（S012）。

使い方: python3 verify_results.py <omc のログ> <結果のフォルダ>
- ログに checkModel の成功が 8 件あること
- RC・SpringMass・HeatCapacity は解析解、部品版（MSL）は方程式版と比べる
- RoomControl はヒステリシスの帯、FluidCircuit は source から sink への正の流量
- ThermalPlant.fmu（Modelica から生成）を FMPy で動かし、陽的オイラー法の漸化式と 1 次遅れの解析解と比べる
- ThermalPlantCVODE.fmu（`--fmiFlags=s:cvode`、S014）は刻み 10 s でも解析解と 1e-3 K 以内
"""
import csv
import math
import sys
from pathlib import Path

OMEGA = math.sqrt(1 - 0.05 ** 2)
ANALYTIC = {
    ('RC', 'v'): lambda t: 1 - math.exp(-t),
    ('SpringMass', 'x'): lambda t: math.exp(-0.05 * t) * (math.cos(OMEGA * t) + 0.05 / OMEGA * math.sin(OMEGA * t)),
    ('HeatCapacity', 'T'): lambda t: 293.15 - 10 * math.exp(-t / 100),
}
TOL = {'RC': 1e-4, 'SpringMass': 1e-3, 'HeatCapacity': 1e-3}
PAIRS = [('RCComponents', 'capacitor.v', 'RC', 'v', 1e-4),
         ('SpringMassComponents', 'mass.s', 'SpringMass', 'x', 1e-3),
         ('HeatCapacityComponents', 'capacity.T', 'HeatCapacity', 'T', 1e-3)]


def load(folder, model):
    with (Path(folder) / f'{model}_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    return {k: [float(r[k]) for r in rows] for k in rows[0]}


def check(log_text, folder):
    """問題の一覧を返す（空なら合格）。各比較の最大差を表示する。"""
    problems = []
    ok = log_text.count('completed successfully')
    if ok < 8:
        problems.append(f'checkModel succeeded {ok}/8')
    for (model, var), f in ANALYTIC.items():
        data = load(folder, model)
        err = max(abs(v - f(t)) for t, v in zip(data['time'], data[var]))
        print(f'{model}.{var}: max|analytic diff| = {err:.3g}')
        if err > TOL[model]:
            problems.append(f'{model}.{var} off by {err:.3g}')
    for comp, cvar, eq, evar, tol in PAIRS:
        a, b = load(folder, comp), load(folder, eq)
        # 出力の時刻は同じ等間隔（stopTime と 500 区間）。イベントで点が増えた場合に備えて長さをそろえる
        n = min(len(a['time']), len(b['time']))
        err = max(abs(x - y) for x, y in zip(a[cvar][:n], b[evar][:n]))
        same_time = max(abs(x - y) for x, y in zip(a['time'][:n], b['time'][:n]))
        print(f'{comp}.{cvar} vs {eq}.{evar}: max diff = {err:.3g} (time grid diff {same_time:.3g})')
        if err > tol or same_time > 1e-9:
            problems.append(f'{comp} differs from {eq} by {err:.3g}')
    room = load(folder, 'RoomControl')
    late = [T for t, T in zip(room['time'], room['T']) if t >= 10000]
    switches = sum(1 for a, b in zip(room['heater'], room['heater'][1:]) if a != b)
    print(f'RoomControl: T after 10000 s in [{min(late):.3f}, {max(late):.3f}] K, heater switches {switches}')
    if not (292.6 <= min(late) and max(late) <= 293.7 and switches >= 2):
        problems.append('RoomControl outside the hysteresis band or not switching')
    fluid = load(folder, 'FluidCircuit')
    flow = min(fluid['pipe.port_a.m_flow'])
    print(f'FluidCircuit: min pipe.port_a.m_flow = {flow:.4g} kg/s')
    if flow <= 0:
        problems.append('FluidCircuit flow is not from source to sink')
    return problems


# FMU の照合の条件: C [J/K]、G [W/K]、TEnv [K]、Q [W]、初期 T [K]、平衡 T [K]（ThermalPlant.mo の既定値と同じ C・G）
FMU_CASE = (1000.0, 10.0, 293.15, 500.0, 293.15, 293.15 + 500.0 / 10.0)


def fmu_inputs():
    import numpy as np
    _, _, t_env, q, _, _ = FMU_CASE
    return np.array([(0.0, t_env, q), (600.0, t_env, q)], dtype=[('time', float), ('TEnv', float), ('Q', float)])


def check_fmu(path):
    """Modelica から生成した CS の FMU を FMPy で動かす。

    OpenModelica 1.27 の CS の FMU は、既定で通信刻みの陽的オイラー法で進む（S012 の CI で、刻み 10 s の
    解析解との差 0.96 K がオイラー法の誤差と一致した）。そこで刻み 10 s ではオイラー法の漸化式と一致すること、
    刻み 1 s では解析解に近づくこと（理論上の最大差は約 0.0924 K）を確かめる。
    """
    from fmpy import simulate_fmu  # FMI の任意群の依存（requirements-fmi.txt）
    c, g, t_env, q, t0, t_eq = FMU_CASE
    inputs = fmu_inputs()
    problems = []
    for step, limit_euler, limit_exact in ((10.0, 1e-6, None), (1.0, None, 0.1)):
        result = simulate_fmu(str(path), stop_time=600, output_interval=step, input=inputs, output=['T'])
        euler, exact_err, euler_err = t0, 0.0, 0.0
        for i, (t, temp) in enumerate(zip(result['time'], result['T'])):
            if i:
                euler += step * (g * (t_env - euler) + q) / c
            euler_err = max(euler_err, abs(temp - euler))
            exact_err = max(exact_err, abs(temp - (t_eq + (t0 - t_eq) * math.exp(-t * g / c))))
        print(f'ThermalPlant.fmu step {step:g} s: max|explicit Euler diff| = {euler_err:.3g} K, max|analytic diff| = {exact_err:.3g} K')
        if limit_euler is not None and euler_err > limit_euler:
            problems.append(f'ThermalPlant.fmu step {step:g} s does not follow explicit Euler ({euler_err:.3g} K)')
        if limit_exact is not None and exact_err > limit_exact:
            problems.append(f'ThermalPlant.fmu step {step:g} s off the analytic solution by {exact_err:.3g} K')
    return problems


def check_fmu_cvode(path):
    """`--fmiFlags=s:cvode` で作った FMU（S014）。刻み 10 s でも解析解に近いこと、積分法の設定が FMU に入っていること。"""
    import zipfile
    from fmpy import simulate_fmu
    with zipfile.ZipFile(path) as z:
        flags = [n for n in z.namelist() if n.startswith('resources/') and n.endswith('_flags.json')]
        text = z.read(flags[0]).decode() if flags else ''
    c, g, t_env, q, t0, t_eq = FMU_CASE
    result = simulate_fmu(str(path), stop_time=600, output_interval=10.0, input=fmu_inputs(), output=['T'])
    err = max(abs(temp - (t_eq + (t0 - t_eq) * math.exp(-t * g / c))) for t, temp in zip(result['time'], result['T']))
    print(f'ThermalPlantCVODE.fmu step 10 s: flags {' '.join(text.split()) or '(none)'}, max|analytic diff| = {err:.3g} K')
    problems = [] if 'cvode' in text.lower() else ['ThermalPlantCVODE.fmu has no cvode flag in resources/*_flags.json']
    return problems + ([] if err < 1e-3 else [f'ThermalPlantCVODE.fmu off the analytic solution by {err:.3g} K'])


def check_closed_loop(folder):
    """S016: 同じ PID の閉ループ（src/Python/controls/thermal_closed_loop.py）を、C 製の熱 FMU と Modelica 由来の 2 つの FMU で回す。

    - 既定（陽的オイラー）版は、手元で計算した陽的オイラー法の閉ループと 1e-9 K 以内（CI で 0.0239 K の差と最終値が一致した）
    - CVODE 版は、保持入力に対して厳密な C 製との差が既定版より小さいこと。残る差（CI で 0.0127 K）は、入力を切り替えた刻みで一度だけ入る誤差（S017 の診断で −0.042 K、その後は植物の応答で減衰）。
      入力の変化で積分器を初期化し直していないためと推定【未確認】
    """
    import subprocess
    import tempfile
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / 'src/Python/controls'))
    from thermal_closed_loop import simulate_loop, control_power
    from extended import PID
    with tempfile.TemporaryDirectory() as tmp:
        native = Path(tmp) / 'ThermalNative.fmu'
        subprocess.run([sys.executable, str(root / 'src/C/thermal-fmu/build.py'), str(native)], check=True)
        reference = simulate_loop(native)
    print(f'closed loop C FMU: first {reference[0][1]:.6f} K, final {reference[-1][3]:.6f} K, energy {sum(r[2] * 10 for r in reference):.6f} J')
    # simulate_loop と同じ PID・刻み・外気で、植物だけを陽的オイラー法にした閉ループ
    pid, temp, euler = PID(0.2, 0.0005), 291.15, []
    for _ in range(0, 3600, 10):
        power = control_power(pid, 295.15, temp, 10, age=0)
        temp += 10 * (10 * (283.15 - temp) + power) / 1000
        euler.append(temp)
    problems, diffs = [], {}
    for name in ('ThermalPlant.fmu', 'ThermalPlantCVODE.fmu'):
        try:
            rows = simulate_loop(Path(folder) / name)
        except Exception as exc:
            problems.append(f'closed loop with {name} failed: {type(exc).__name__}: {exc}')
            continue
        diffs[name] = max(abs(a[3] - b[3]) for a, b in zip(rows, reference))
        to_euler = max(abs(a[3] - e) for a, e in zip(rows, euler))
        print(f'closed loop {name}: first {rows[0][1]:.6f} K, final {rows[-1][3]:.6f} K, '
              f'max|diff vs C FMU| = {diffs[name]:.3g} K, max|diff vs explicit Euler loop| = {to_euler:.3g} K')
        if name == 'ThermalPlant.fmu' and to_euler > 1e-9:
            problems.append(f'closed loop {name} does not follow the explicit Euler loop ({to_euler:.3g} K)')
    if len(diffs) == 2 and not diffs['ThermalPlantCVODE.fmu'] < diffs['ThermalPlant.fmu']:
        problems.append('closed loop with the CVODE FMU is not closer to the C FMU than the Euler FMU')
    return problems


def diagnose_input_step(folder):
    """S017（診断だけ、合否に使わない）: 入力 Q を 0 → 500 W に切り替える開ループを、保持入力の厳密な更新と刻みごとに比べる。"""
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / 'src/Python/controls'))
    from thermal_closed_loop import ThermalFMU
    c, g, t_env, dt = 1000.0, 10.0, 283.15, 10.0
    a = -math.expm1(-dt * g / c)
    for name in ('ThermalPlant.fmu', 'ThermalPlantCVODE.fmu'):
        with ThermalFMU(Path(folder) / name, initial=291.15, stop=200) as plant:
            exact, diffs = 291.15, []
            for k in range(20):
                q = 0.0 if k < 5 else 500.0
                plant.step(k * dt, dt, t_env, q)
                exact += (t_env + q / g - exact) * a
                diffs.append(plant.temperature() - exact)
        print(f'diagnose {name}: diff per step [K] ' + ' '.join(f'{d:+.2e}' for d in diffs))


def main(log_path, folder):
    problems = check(Path(log_path).read_text(), folder)
    fmu = Path(folder) / 'ThermalPlant.fmu'
    problems += check_fmu(fmu) if fmu.is_file() else ['ThermalPlant.fmu was not generated']
    cvode = Path(folder) / 'ThermalPlantCVODE.fmu'
    problems += check_fmu_cvode(cvode) if cvode.is_file() else ['ThermalPlantCVODE.fmu was not generated']
    problems += check_closed_loop(folder)
    try:
        diagnose_input_step(folder)
    except Exception as exc:  # 診断の失敗は合否に入れない
        print(f'diagnose failed: {type(exc).__name__}: {exc}')
    for p in problems:
        print('FAIL:', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
