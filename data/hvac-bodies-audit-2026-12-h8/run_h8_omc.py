#!/usr/bin/env python3
"""S240 (hvac eighth pages audit, symbol h8): the omc control behind the audit.  The local omc is 1.28.0-dev.beta.2 (the book and CI pin 1.27.2; not run there).

Usage (repository root): python3 data/hvac-bodies-audit-2026-12-h8/run_h8_omc.py
Writes next to this script: sensor_sink_control.csv (the outlet temperature sensor of the stagnating collector with the sink boundary at 10, 20 and 30 degC).
tests/test_hvac_bodies_h8.py only reads it.  One omc process at a time; waits for idle CPU >= 40 % and available memory >= 3000 MB (60 s steps, at most 15).
Builds in a temporary folder (the library may write tmp/ there); child processes are limited to 6 GB of address space and 20 minutes.
"""
import csv
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Modelica/hvac-experiments/renewables'))
import refresh_hvac_renewables as R  # noqa: E402

CASES = (('StagSink10', 10.0), ('StagSink30', 30.0))
OV = 'HDirNor=900,HDifHor=100,m_flow=0,hSol=12,TIn=293.15'
STOP, STEP = 28800, 3600


def build(tmp, cls):
    mos = Path(tmp) / 'build.mos'
    mos.write_text('\n'.join([
        'loadModel(Modelica, {"4.1.0"}); getErrorString();',
        'loadModel(Buildings, {"12.1.2"}); getErrorString();',
        f'loadFile("{R.MO}"); getErrorString();',
        f'loadFile("{HERE / "H8Ctl.mo"}"); getErrorString();',
        f'cd("{tmp}");',
        f'buildModel(H8Ctl.{cls}, stopTime={STOP}, numberOfIntervals={STOP // STEP}, tolerance=1e-8, outputFormat="csv"); getErrorString();',
    ]) + '\n', encoding='utf-8')
    rc, log = R.run(['omc', str(mos)], tmp, f'build {cls}')
    if not (Path(tmp) / f'H8Ctl.{cls}').is_file():
        raise SystemExit(f'build failed: {cls}\n{R.scrub(log[-2000:], tmp)}')


def run_case(tmp, cls):
    result = Path(tmp) / f'{cls}.res.csv'
    xml = Path(tmp) / f'H8Ctl.{cls}_init.xml'
    text = xml.read_text(encoding='utf-8')
    text = re.sub(r'stopTime(\s*)=(\s*)"[^"]*"', lambda m: f'stopTime{m.group(1)}={m.group(2)}"{STOP}"', text, count=1)
    text = re.sub(r'stepSize(\s*)=(\s*)"[^"]*"', lambda m: f'stepSize{m.group(1)}={m.group(2)}"{STEP}"', text, count=1)
    xml.write_text(text, encoding='utf-8')
    rc, log = R.run([str(Path(tmp) / f'H8Ctl.{cls}'), f'-r={result}', '-outputFormat=csv', '-variableFilter=time|TOutC|TSegLastC', f'-override={OV}'], tmp, f'run {cls}')
    if rc != 0 or not result.is_file():
        raise SystemExit(f'run failed: {cls}\n{R.scrub(log[-2000:], tmp)}')
    with result.open(newline='') as f:
        rows = list(csv.DictReader(f))
    return rows[-1]


def main():
    tmp = Path(tempfile.mkdtemp(prefix='hvac_h8_'))
    out = [{'sink_C': 20.0, 'source': 'data/hvac-renewables-omc/stagnation.csv (stag_900, 40 h run)', 'sensor_C': None, 'last_volume_C': None}]
    try:
        for cls, sink in CASES:
            work = tmp / cls
            work.mkdir()
            R.guard(cls)
            build(work, cls)
            R.guard(cls)
            r = run_case(work, cls)
            out.append({'sink_C': sink, 'source': f'H8Ctl.{cls}, 8 h run', 'sensor_C': float(r['TOutC']), 'last_volume_C': float(r['TSegLastC'])})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with (ROOT / 'data/hvac-renewables-omc/stagnation.csv').open(newline='') as f:
        base = [x for x in csv.DictReader(f) if x['case'] == 'stag_900'][-1]
    out[0]['sensor_C'], out[0]['last_volume_C'] = float(base['TOutSensor_C']), float(base['TLastVolume_C'])
    for r in out:
        r['mean_of_sink_and_last_volume_C'] = 0.5 * (r['sink_C'] + r['last_volume_C'])
    with (HERE / 'sensor_sink_control.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator='\n')
        w.writeheader()
        for r in out:
            w.writerow({k: (f'{v:.8g}' if isinstance(v, float) else v) for k, v in r.items()})
    print('written', HERE / 'sensor_sink_control.csv')


if __name__ == '__main__':
    main()
