#!/usr/bin/env python3
"""手元の omc で、階層モデルとイベントのあるモデルの前進感度、FMU の variability の書き出しを実行し、data/optimization-extra-b/ の omc_*.csv と provenance.json を書き直す（S160、L1-15・L3-11）。

使い方（リポジトリ直下）: python3 src/Modelica/optimization-experiments/refresh_optimization_extra_b.py
- omc を呼ぶのはこのスクリプトだけ。ページの表と照合（src/Python/figures/fig_optimization_extra_b.py）は書いた CSV から作り、omc を要らない
- モデルは ExtraExperiments.mo。一時フォルダで buildModel / buildModelFMU し、できた実行体を -override で何度も動かす。ビルド物は一時フォルダに置き、コミットしない
- 実行時間は CSV に入れない。FMU の実行（FMPy など）はしない（omc が書き出した modelDescription.xml を読むだけ）
"""
import csv
import datetime
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Modelica/optimization-experiments'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import refresh_optimization_om as om  # noqa: E402  (build・run_exe・read_mat・closed_form を借りる)

OUT = ROOT / 'data/optimization-extra-b'
MODEL = ROOT / 'src/Modelica/optimization-experiments/ExtraExperiments.mo'
PKG = 'ExtraExperiments'
TOL = '1e-10'
HIER_T = 10000.0
EVENT_T = 21600.0
EVENT_TIMES = (172.8, 3024.0, 21600.0)       # 172.8 s は最初の切り替え（約 345 s）より前
EVENT_PARAMS = (('G', 100.0), ('C', 1e6), ('Qmax', 3000.0), ('Tlow', 20.0), ('Thigh', 21.0))
FD_H = (1e-2, 1e-3, 1e-4)


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def at(series, t):
    times = series['time']
    k = min(range(len(times)), key=lambda i: abs(times[i] - t))
    if abs(times[k] - t) > 1e-6:
        raise SystemExit(f'time {t} is not on the output grid (nearest {times[k]})')
    return k


def run(folder, cls, flags, tag):
    rc, log, res, _ = om.run_exe(folder, cls, flags, tag, fmt='mat')
    if rc != 0:
        raise SystemExit(f'{cls} {flags} failed\n{log[-1500:]}')
    return om.read_mat(res), log


def hier_part(folder):
    rows = []
    closed_g = om.closed_form(HIER_T, 'G')
    scaled_ref = closed_g * 100.0
    for case, cls, var in (('flat: G at the top', 'Flat', '$Sensitivities.G.T'), ('passed down: wall(G = G)', 'Passed', '$Sensitivities.G.wall.T')):
        s, _ = run(folder, f'{PKG}.{cls}', ['-s=ida', '-idaSensitivity', f'-tolerance={TOL}'], f'hier_{cls}')
        v = s[var][-1] * 100.0
        rows.append((case, 'G', var, om.number(v), om.number(scaled_ref), f'{abs(v - scaled_ref) / abs(scaled_ref):.2e}', ''))
    s, log = run(folder, f'{PKG}.Inner', ['-s=ida', '-idaSensitivity', f'-tolerance={TOL}'], 'hier_Inner')
    names = sorted(n for n in s if n.startswith('$Sensitivities.'))
    wall_g = [n for n in names if '.G.' in n or n.startswith('$Sensitivities.wall.G')]
    # -override of the inner parameter: accepted, and it acts (T at 10000 s against the closed form for G = 200)
    t200, log200 = run(folder, f'{PKG}.Inner', ['-s=ida', f'-tolerance={TOL}', '-override=wall.G=200'], 'hier_Inner_200')
    ref200 = om.ident.TOUT + (om.ident.Q / 200.0) * (1 - math.exp(-HIER_T * 200.0 / om.ident.C))
    rows.append(('inside only: wall.G = 100', 'wall.G', ';'.join(wall_g) or '(none)', '', '', '',
                 f'accepted; T(10000) with wall.G=200 differs from the closed form by {abs(t200["T"][-1] - ref200):.1e} K; warnings: {om.override_warnings(log200) or "none"}'))
    _, logp = run(folder, f'{PKG}.Passed', ['-s=ida', f'-tolerance={TOL}', '-override=wall.G=200'], 'hier_Passed_200')
    rows.append(('passed down: wall(G = G)', 'wall.G', '(see above)', '', '', '', f'not overridable: {om.override_warnings(logp) or "no warning"}'))
    write_csv('omc_hier.csv', ('case', 'parameter', 'sensitivity_variable', 'ida_G_dT_dG_k', 'closed_form_k', 'rel_error', 'override_wall_g'), rows)
    return names


def event_part(folder):
    cls = f'{PKG}.Thermostat'
    base, _ = run(folder, cls, ['-s=ida', f'-tolerance={TOL}'], 'ev_base')
    sens, _ = run(folder, cls, ['-s=ida', '-idaSensitivity', f'-tolerance={TOL}'], 'ev_sens')
    rows = []
    for name, val in EVENT_PARAMS:
        fd = {}
        for h in FD_H:
            up, _ = run(folder, cls, ['-s=ida', f'-tolerance={TOL}', f'-override={name}={val * (1 + h)!r}'], 'ev_up')
            dn, _ = run(folder, cls, ['-s=ida', f'-tolerance={TOL}', f'-override={name}={val * (1 - h)!r}'], 'ev_dn')
            fd[h] = [(up['T'][at(up, t)] - dn['T'][at(dn, t)]) / (2 * h * val) for t in EVENT_TIMES]
        for i, t in enumerate(EVENT_TIMES):
            ida = sens[f'$Sensitivities.{name}.T'][at(sens, t)]
            rows.append((name, f'{t:g}', om.number(ida), *[om.number(fd[h][i]) for h in FD_H]))
    write_csv('omc_event_sens.csv', ('parameter', 'time_s', 'ida', 'fd_h1e-2', 'fd_h1e-3', 'fd_h1e-4'), rows)
    return len(base['time'])


def fmu_part(omc, tmp):
    folder = Path(tmp) / 'fmu'
    folder.mkdir()
    mos = folder / 'b.mos'
    mos.write_text(f'loadFile("{MODEL}"); getErrorString();\n'
                   f'buildModelFMU({PKG}.TunableProbe, version="2.0", fmuType="cs"); getErrorString();\n'
                   f'buildModelFMU({PKG}.TunableProbe, version="3.0", fmuType="cs"); getErrorString();\n', encoding='utf-8')
    log = om.omc_run(omc, mos, folder)
    fmu = next(folder.glob('*.fmu'), None)
    if fmu is None:
        raise SystemExit('FMU export failed\n' + log[-1500:])
    with zipfile.ZipFile(fmu) as z:
        xml = z.read('modelDescription.xml').decode()
    rows = []
    for name, how in (('C', 'parameter C = 1000'), ('G', 'parameter G = 10'), ('Gx', 'annotation(Evaluate = false)'), ('G2', 'G2 = 2*G (depends on a parameter)'),
                      ('Gy', 'fixed = false (initial equation)'), ('n', 'Integer parameter')):
        m = re.search(r'<ScalarVariable\s+name="' + re.escape(name) + r'"(.*?)>', xml, re.S)
        if m is None:
            raise SystemExit(f'{name} not in modelDescription.xml')
        v = re.search(r'variability="(\w+)"', m.group(1))
        c = re.search(r'causality="(\w+)"', m.group(1))
        rows.append((how, name, c.group(1) if c else '', v.group(1) if v else ''))
    write_csv('omc_tunable_probe.csv', ('written as', 'name', 'causality', 'variability'), rows)
    msg = re.search(r'"(Error: [^"]*)"', log)
    write_csv('omc_fmi3_export.csv', ('request', 'result'), [('buildModelFMU(version="3.0")', (msg.group(1).strip() if msg else 'no error message found'))])
    return [r[3] for r in rows]


def main():
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found', file=sys.stderr)
        return 1
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = om.build(omc, tmp, 'sens', [str(MODEL)], ['--calculateSensitivities'],
                          [(f'{PKG}.Flat', HIER_T, 'method="ida", ', 'mat'), (f'{PKG}.Passed', HIER_T, 'method="ida", ', 'mat'), (f'{PKG}.Inner', HIER_T, 'method="ida", ', 'mat'),
                           (f'{PKG}.Thermostat', EVENT_T, 'method="ida", ', 'mat')])
        names = hier_part(folder)
        points = event_part(folder)
        variabilities = fmu_part(omc, tmp)
    prov = {'omc': version, 'date': datetime.date.today().isoformat(), 'command': 'python3 src/Modelica/optimization-experiments/refresh_optimization_extra_b.py',
            'models': f'src/Modelica/optimization-experiments/ExtraExperiments.mo ({PKG}.Flat, Passed, Inner, Thermostat, TunableProbe)',
            'flags': f'--calculateSensitivities; -s=ida -idaSensitivity -tolerance={TOL}',
            'not_run': 'no FMU was executed (omc only writes modelDescription.xml here); no FMI 3.0 FMU exists in this run',
            'timing': 'wall times are not stored'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2) + '\n', encoding='utf-8')
    print(f'wrote data/optimization-extra-b/omc_*.csv ({version}); thermostat output points {points}; inner sensitivity names {names}; variabilities {variabilities}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
