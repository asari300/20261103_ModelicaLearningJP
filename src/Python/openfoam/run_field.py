#!/usr/bin/env python3
"""Run a copied Foundation-12 solid slab in synchronized single-step segments."""
import argparse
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
    a = p.parse_args()
    if not math.isfinite(a.dt) or a.dt <= 0 or a.steps < 1: p.error('dt and steps must be positive')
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
        patches (cold);
        executeControl timeStep;
        executeInterval 1;
        writeControl timeStep;
        writeInterval 1;
    }
}
''' % (format(start, '.12g'), time_name, format(a.dt, '.12g'))
        (dest/'system/controlDict').write_text(control, encoding='ascii')
        subprocess.run(['foamRun', '-case', str(dest)], check=True)
        result = exchange(dest, time_name+'/wallHeatFlux', time_name+'/T', patch='cold', areas=[1.0], area_unit='m2', step=step, time_s=end, dt_s=a.dt, temperature_k=temp, capacity_j_k=10000.0)
        temp = result['temperature_k']
        print(result, flush=True)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print('coupling stopped: ' + str(exc), file=sys.stderr)
        sys.exit(1)
