#!/usr/bin/env python3
"""熱 FMU（fmiprecice）とヒーター（pyprecice）を preCICE で連成し、最終の室温を解析的な定常値と比べる（S010）。

前提: libprecice 3、`pip install -r src/Python/precice/requirements.txt`、熱 FMU（`src/C/thermal-fmu/build.py`）。
リポジトリの根で `python src/Python/precice/run.py` と実行する。合えば 0、外れれば 1 で終わる。
"""
import csv
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / 'src/Python/precice'
OUT = ROOT / 'data/cache/precice'
# 熱 FMU の既定値（src/C/thermal-fmu/README.md）とヒーターの設定（heater.py）
G, T_ENV = 10.0, 293.15
K, T_SET = 50.0, 298.15


def main():
    fmu = ROOT / 'data/cache/thermal-native/ThermalNative.fmu'
    if not fmu.is_file():
        subprocess.run([sys.executable, str(ROOT / 'src/C/thermal-fmu/build.py')], cwd=ROOT, check=True)
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    fmiprecice = shutil.which('fmiprecice', path=str(Path(sys.executable).parent)) or 'fmiprecice'
    room = subprocess.Popen([fmiprecice, str(HERE / 'room-fmi-settings.json'), str(HERE / 'room-precice-settings.json')], cwd=ROOT)
    heater = subprocess.Popen([sys.executable, str(HERE / 'heater.py')], cwd=ROOT)
    codes = [p.wait(timeout=600) for p in (room, heater)]
    if any(codes):
        print(f'participants exited with {codes}', file=sys.stderr)
        return 1
    with (OUT / 'room.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    # 熱 FMU の T と Q の列（fmpy の write_csv は見出しの名前をそのまま使う）
    time, temperature = float(rows[-1]['time']), float(rows[-1]['T'])
    expected = (G * T_ENV + K * T_SET) / (G + K)
    error = abs(temperature - expected)
    print(f'rows={len(rows)} t_end={time:g} s T_end={temperature:.9f} K expected={expected:.9f} K error={error:.3g} K')
    return 0 if time == 3600 and error < 1e-6 else 1


if __name__ == '__main__':
    sys.exit(main())
