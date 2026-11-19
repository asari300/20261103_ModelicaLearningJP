#!/usr/bin/env python3
"""1 次元の固体スラブ（OpenFOAM laplacianFoam + preCICE OpenFOAM adapter）と熱 FMU（fmiprecice）を連成して回す（S020）。

前提: OpenFOAM（ESI 系）の環境を読み込み済み（blockMesh・laplacianFoam が PATH にある）、adapter をビルドして
libpreciceAdapterFunctionObject.so が使える、libprecice 3 と `pip install -r src/Python/precice/requirements.txt`、熱 FMU。
リポジトリの根で `python3 src/OpenFOAM/precice-slab/run.py [作業フォルダ]`。作業フォルダの既定は data/cache/precice-openfoam。
作業フォルダ/solid（ケースの複製、OpenFOAM の cwd）と作業フォルダ/room（fmiprecice の cwd）は、どちらも 1 つ上が作業フォルダで、
precice-config.xml の `exchange-directory=".."` がそこを指す。合否は check.py（別の呼び出し）。
"""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent

# src/Python/precice/run.py の wait_both（片方が失敗したら相手を止める）。同じ名前の run.py なので、パスを指定して読む
_spec = importlib.util.spec_from_file_location('precice_run', ROOT / 'src/Python/precice/run.py')
wait_both = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wait_both)


def main(argv):
    work = Path(argv[0]).resolve() if argv else ROOT / 'data/cache/precice-openfoam'
    fmu = ROOT / 'data/cache/thermal-native/ThermalNative.fmu'
    if not fmu.is_file():
        subprocess.run([sys.executable, str(ROOT / 'src/C/thermal-fmu/build.py')], cwd=ROOT, check=True)
    if work.exists():
        print(f'refusing to overwrite {work}', file=sys.stderr)
        return 1
    (work / 'room').mkdir(parents=True)
    solid = work / 'solid'
    shutil.copytree(HERE / 'case', solid)
    shutil.copy2(HERE / 'precice-config.xml', work / 'precice-config.xml')
    settings = json.loads((HERE / 'room-fmi-settings.json').read_text())
    settings['simulation_params']['fmu_file_name'] = str(fmu)
    settings['simulation_params']['output_file_name'] = str(work / 'room.csv')
    (work / 'room-fmi-settings.json').write_text(json.dumps(settings, indent=2))
    shutil.copy2(HERE / 'room-precice-settings.json', work / 'room-precice-settings.json')
    with (work / 'log.blockMesh').open('wb') as log:
        subprocess.run(['blockMesh'], cwd=solid, check=True, stdout=log, stderr=subprocess.STDOUT)
    fmiprecice = shutil.which('fmiprecice', path=str(Path(sys.executable).parent)) or 'fmiprecice'
    with (work / 'log.room').open('wb') as room_log, (work / 'log.solid').open('wb') as solid_log:
        room = subprocess.Popen([fmiprecice, str(work / 'room-fmi-settings.json'), str(work / 'room-precice-settings.json')],
                                cwd=work / 'room', stdout=room_log, stderr=subprocess.STDOUT)
        foam = subprocess.Popen(['laplacianFoam'], cwd=solid, stdout=solid_log, stderr=subprocess.STDOUT)
        codes = wait_both.wait_both(room, foam, timeout=1800)
    print(f'participants exited with Room={codes[0]} Solid={codes[1]}; work folder {work}')
    return 1 if any(codes) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
