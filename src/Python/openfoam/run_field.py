#!/usr/bin/env python3
"""Run a copied Foundation-12 solid slab in synchronized single-step segments."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from field_adapter import exchange


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination', help='new case directory; never overwrites')
    p.add_argument('--dt', type=float, default=1.0, help='solver and exchange step, seconds')
    p.add_argument('--steps', type=int, default=10)
    p.add_argument('--capacity', type=float, default=10000.0, help='0D heat capacity, J/K')
    a = p.parse_args()
    if not math.isfinite(a.dt) or a.dt <= 0 or a.steps < 1 or not math.isfinite(a.capacity) or a.capacity <= 0: p.error('dt, steps and capacity must be positive')
    for tool in ('foamRun', 'blockMesh'):
        if not shutil.which(tool): p.error(tool + ' unavailable; Foundation 12 environment required')
    dest = Path(a.destination).absolute()
    if dest.exists() or dest.is_symlink(): p.error('destination already exists')
    source = Path(__file__).resolve().parents[2] / 'OpenFOAM' / 'solid-slab'
    if dest.is_relative_to(source): p.error('destination must be outside source')
    shutil.copytree(source, dest)
    subprocess.run(['blockMesh', '-case', str(dest)], check=True)
    temp = 300.0
    for step in range(a.steps):
        start = step*a.dt
        end = (step+1)*a.dt
        if not math.isfinite(end): raise ValueError('nonfinite time')
        time_name = format(end, '.12g')
        if (dest/time_name).exists(): raise ValueError('output time already exists')
        # controlDict は ASCII で書く。patches の hot は熱収支の確認用（check_coupling.py）で、交換するのは cold だけ
        control = '''FoamFile { format ascii; class dictionary; object controlDict; }
application foamRun;
solver solid;
startFrom startTime;
startTime %s;
stopAt endTime;
endTime %s;
deltaT %s;
writeControl timeStep;
writeInterval 1;
writeFormat ascii;
writePrecision 12;
timeFormat general;
timePrecision 12;
functions
{
    wallHeatFlux1
    {
        type wallHeatFlux;
        libs ("libfieldFunctionObjects.so");
        patches (hot cold);
        executeControl timeStep;
        executeInterval 1;
        writeControl timeStep;
        writeInterval 1;
    }
}
''' % (format(start, '.12g'), time_name, format(a.dt, '.12g'))
        (dest/'system/controlDict').write_text(control, encoding='ascii')
        with (dest/'log.foamRun').open('ab') as log:  # 区間ごとの出力は 1 つのファイルに追記する
            subprocess.run(['foamRun', '-case', str(dest)], check=True, stdout=log, stderr=subprocess.STDOUT)
        # 次の区間の foamRun は開始時刻の wallHeatFlux を（更新した 0D の温度で）書き直すので、交換に使った値を残しておく（S015）
        shutil.copy2(dest/time_name/'wallHeatFlux', dest/time_name/'wallHeatFlux.at_exchange')
        result = exchange(dest, time_name+'/wallHeatFlux', time_name+'/T', patch='cold', areas=[1.0], area_unit='m2', step=step, time_s=end, dt_s=a.dt, temperature_k=temp, capacity_j_k=a.capacity)
        temp = result['temperature_k']
        print(result, flush=True)
        with (dest/'coupling.jsonl').open('a', encoding='utf-8') as out:  # 1 行 1 区間。check_coupling.py が読む
            out.write(json.dumps({**result, 'dt_s': a.dt, 'capacity_j_k': a.capacity, 'area_m2': 1.0}) + '\n')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print('coupling stopped: ' + str(exc), file=sys.stderr)
        sys.exit(1)
