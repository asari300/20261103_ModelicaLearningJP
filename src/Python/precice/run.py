#!/usr/bin/env python3
"""熱 FMU（fmiprecice）とヒーター（pyprecice）を preCICE で連成し、最終の室温を解析的な定常値と比べる（S010）。

前提: libprecice 3、`pip install -r src/Python/precice/requirements.txt`、熱 FMU（`src/C/thermal-fmu/build.py`）。
リポジトリの根で `python src/Python/precice/run.py [FMU のパス]` と実行する。合えば 0、外れれば 1 で終わる。
FMU を渡すと Room をその FMU にする（S018: Modelica 由来の ThermalPlant / ThermalPlantCVODE。変数名 T・Q は同じ）。
"""
import csv
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / 'src/Python/precice'
OUT = ROOT / 'data/cache/precice'
# 熱 FMU の既定値（src/C/thermal-fmu/README.md）とヒーターの設定（heater.py）
G, T_ENV = 10.0, 293.15
K, T_SET = 50.0, 298.15


def wait_both(*procs, timeout=600, poll=0.5):
    """両方の終了を待つ。片方が失敗で終わったら、相手を待たずに止める（相手は接続を待ち続けるため）。"""
    deadline = time.monotonic() + timeout
    try:
        while any(p.poll() is None for p in procs):
            if any(p.returncode not in (None, 0) for p in procs) or time.monotonic() > deadline:
                break
            time.sleep(poll)
        return [p.returncode if p.returncode is not None else 'killed' for p in procs]
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
                p.wait()


def main(argv):
    fmu = Path(argv[0]).resolve() if argv else ROOT / 'data/cache/thermal-native/ThermalNative.fmu'
    if not argv and not fmu.is_file():
        subprocess.run([sys.executable, str(ROOT / 'src/C/thermal-fmu/build.py')], cwd=ROOT, check=True)
    if not fmu.is_file():
        print(f'FMU not found: {fmu}', file=sys.stderr)
        return 1
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    # 設定の FMU のパスだけを差し替えた写しを使う（教材の room-fmi-settings.json は変えない）
    settings = json.loads((HERE / 'room-fmi-settings.json').read_text())
    settings['simulation_params']['fmu_file_name'] = str(fmu)
    room_settings = OUT / 'room-fmi-settings.json'
    room_settings.write_text(json.dumps(settings, indent=2))
    fmiprecice = shutil.which('fmiprecice', path=str(Path(sys.executable).parent)) or 'fmiprecice'
    room = subprocess.Popen([fmiprecice, str(room_settings), str(HERE / 'room-precice-settings.json')], cwd=ROOT)
    heater = subprocess.Popen([sys.executable, str(HERE / 'heater.py')], cwd=ROOT)
    codes = wait_both(room, heater)
    if any(codes):
        print(f'participants exited with {codes} (room, heater)', file=sys.stderr)
        return 1
    with (OUT / 'room.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    # 熱 FMU の T と Q の列（fmpy の write_csv は見出しの名前をそのまま使う）
    t_end, temperature = float(rows[-1]['time']), float(rows[-1]['T'])
    expected = (G * T_ENV + K * T_SET) / (G + K)
    error = abs(temperature - expected)
    print(f'{fmu.name}: rows={len(rows)} t_end={t_end:g} s T_end={temperature:.9f} K expected={expected:.9f} K error={error:.3g} K')
    return 0 if t_end == 3600 and error < 1e-6 else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
