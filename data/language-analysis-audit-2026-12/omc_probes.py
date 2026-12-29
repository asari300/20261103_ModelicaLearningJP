#!/usr/bin/env python3
"""S289 audit (L1-6, L2-10, L2-12): runs of linearize and of variants of the analysis models with the local omc (1.28.0-dev), own mos files (omc_run.py is read, not changed).

Usage (repository root, TMPDIR inside the worktree, CPU idle, no other omc): .venv/bin/python data/language-analysis-audit-2026-12/omc_probes.py <work folder inside the worktree> <group>
group `lin` (one omc process): linearize of the page's models and variants
  noflag     linearize without --linearizationDumpLanguage: is linearized_model.mo written
  time       default stopTime (the page's models say StopTime = 20000, the guide says 1.0), stopTime = 5000: the point of the linearization
  names      the order of the states: declared (xb, xa); (b, A, a, B); an array x[1..11]
  io         an input and no output, an output and no input, the page's LinNoIO: the file and getErrorString
  delta      LinLoopPID with the runtime flag -deltaXLinearize = 1e-3 ... 1e-12 (the guide: the delta x of the numerical differentiation of the linearization)
group `cmp` (one omc process): ThermoWhen ref (200 intervals) and coarse (30) as mat files, diffSimulationResults of the two (default and loose tolerances), and a fresh ref csv
Writes omc_probes_<group>.json.
"""
import csv
import json
import math
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODELS = ROOT / 'src/Modelica/language-experiments'

NAMES_AB = '''model NameAB
  input Real u(start = 1);
  output Real y;
  Real xb(start = 0, fixed = true);
  Real xa(start = 0, fixed = true);
equation
  der(xb) = -xb + xa + u;
  der(xa) = -2 * xa + xb;
  y = xb;
end NameAB;
'''
NAMES_CASE = '''model NameCase
  input Real u(start = 1);
  output Real y;
  Real b(start = 0, fixed = true);
  Real A(start = 0, fixed = true);
  Real a(start = 0, fixed = true);
  Real B(start = 0, fixed = true);
equation
  der(b) = -1 * b + u;
  der(A) = -2 * A + u;
  der(a) = -3 * a + u;
  der(B) = -4 * B + u;
  y = b + A + a + B;
end NameCase;
'''
NAMES_IDX = '''model NameIdx
  input Real u(start = 1);
  output Real y;
  Real x[11](each start = 0, each fixed = true);
equation
  for i in 1:11 loop
    der(x[i]) = -i * x[i] + u;
  end for;
  y = sum(x);
end NameIdx;
'''
IN_ONLY = '''model InOnly
  input Real u(start = 0.5);
  Real T(start = 0, fixed = true);
equation
  1e6 * der(T) = 3000 * u - 100 * T;
end InOnly;
'''
OUT_ONLY = '''model OutOnly
  output Real y;
  Real T(start = 0, fixed = true);
equation
  1e6 * der(T) = 1500 - 100 * T;
  y = T;
end OutOnly;
'''


def mos_case(tmp, d, text, name):
    (tmp / d).mkdir(exist_ok=True)
    (tmp / d / f'{name}.mo').write_text(text, encoding='utf-8')


def scrub(s, tmp):
    s = s.replace(str(tmp), '<TMP>').replace(str(ROOT), '<REPO>')
    return re.sub(r'/home/\S+', '<PATH>', s)


def run_lin(tmp):
    mos = []
    order = []

    def case(d, loadpath, model, stmt, after_flag=True):
        (tmp / d).mkdir(exist_ok=True)
        order.append(d)
        mos.append(f'loadFile("{loadpath}"); getErrorString();')
        mos.append(f'cd("{tmp / d}");')
        mos.append(f'"@@{d}@@"; {stmt}; getErrorString(); "@@END@@";')

    an = MODELS / 'analysis'
    case('noflag', an / 'LinRoom1.mo', 'LinRoom1', 'linearize(LinRoom1, stopTime=0)')
    mos.append('setCommandLineOptions("--linearizationDumpLanguage=modelica"); getErrorString();')
    case('time_default', an / 'LinRad.mo', 'LinRad', 'linearize(LinRad)')
    case('time_5000', an / 'LinRad.mo', 'LinRad', 'linearize(LinRad, startTime=0, stopTime=5000)')
    for d, text, model in (('names_ab', NAMES_AB, 'NameAB'), ('names_case', NAMES_CASE, 'NameCase'), ('names_idx', NAMES_IDX, 'NameIdx'), ('io_in_only', IN_ONLY, 'InOnly'), ('io_out_only', OUT_ONLY, 'OutOnly')):
        (tmp / d).mkdir(exist_ok=True)
        (tmp / d / f'{model}.mo').write_text(text, encoding='utf-8')
        case(d, tmp / d / f'{model}.mo', model, f'linearize({model}, stopTime=0)')
    case('io_noio', an / 'LinNoIO.mo', 'LinNoIO', 'linearize(LinNoIO, stopTime=0)')
    case('delta_default', an / 'LinLoopPID.mo', 'LinLoopPID', 'linearize(LinLoopPID, stopTime=0)')
    for exp in (3, 5, 8, 10, 12):
        case(f'delta_1e-{exp}', an / 'LinLoopPID.mo', 'LinLoopPID', f'linearize(LinLoopPID, stopTime=0, simflags="-deltaXLinearize=1e-{exp}")')
    script = tmp / 'lin.mos'
    script.write_text('\n'.join(mos) + '\n', encoding='utf-8')
    done = subprocess.run(['omc', script.name], cwd=tmp, capture_output=True, text=True, timeout=1800)
    stages = {m.group(1): m.group(2) for m in re.finditer(r'^"@@(\w+)@@"\n(.*?)^"@@END@@"$', done.stdout, re.S | re.M)}
    out = {'omc_returncode': done.returncode, 'cases': {}}
    for d in order:
        f = tmp / d / 'linearized_model.mo'
        out['cases'][d] = {'stdout': scrub(stages.get(d, ''), tmp).strip(), 'file': scrub(f.read_text(encoding='utf-8'), tmp) if f.exists() else None}
    out['stderr'] = scrub(done.stderr, tmp)[-2000:]
    return out


def delta_value():
    return math.sqrt(sys.float_info.epsilon * 20)


def read_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        rd = csv.reader(f)
        head = next(rd)
        cols = {h: [] for h in head}
        for row in rd:
            for h, v in zip(head, row):
                cols[h].append(float(v))
    return cols


def run_cmp(tmp):
    ev = MODELS / 'events/ThermoWhen.mo'
    (tmp / 'cmp').mkdir(exist_ok=True)
    mos = [f'loadFile("{ev}"); getErrorString();', f'cd("{tmp / "cmp"}");']
    for key, n in (('ref', 200), ('coarse', 30)):
        mos.append(f'simulate(ThermoWhen, startTime=0, stopTime=20000, numberOfIntervals={n}, tolerance=1e-10, method="dassl", outputFormat="mat", fileNamePrefix="{key}"); getErrorString();')
    mos.append('simulate(ThermoWhen, startTime=0, stopTime=20000, numberOfIntervals=200, tolerance=1e-10, method="dassl", outputFormat="csv", fileNamePrefix="refcsv"); getErrorString();')
    diffs = [('default', ''), ('loose', ', relTol=1e-1, relTolDiffMinMax=1e-1, rangeDelta=1.0')]
    for tag, extra in diffs:
        mos.append(f'"@@diff_{tag}@@"; diffSimulationResults("ref_res.mat", "coarse_res.mat", "diff_{tag}"{extra}); getErrorString(); "@@END@@";')
        mos.append(f'"@@diffvar_{tag}@@"; diffSimulationResults("ref_res.mat", "coarse_res.mat", "diffT_{tag}"{extra}, vars={{"T"}}); getErrorString(); "@@END@@";')
        mos.append(f'"@@diffheat_{tag}@@"; diffSimulationResults("ref_res.mat", "coarse_res.mat", "diffH_{tag}"{extra}, vars={{"heater"}}); getErrorString(); "@@END@@";')
    mos.append('"@@same@@"; diffSimulationResults("ref_res.mat", "ref_res.mat", "diff_same"); getErrorString(); "@@END@@";')
    # the default of -deltaXLinearize written out (the guide: sqrt(DBL_EPSILON * 2e1)): does it give the recorded matrices?
    delta = delta_value()
    (tmp / 'delta_explicit').mkdir(exist_ok=True)
    mos += ['setCommandLineOptions("--linearizationDumpLanguage=modelica"); getErrorString();', f'loadFile("{MODELS / "analysis/LinLoopPID.mo"}"); getErrorString();', f'cd("{tmp / "delta_explicit"}");',
            f'"@@delta_explicit@@"; linearize(LinLoopPID, stopTime=0, simflags="-deltaXLinearize={delta!r}"); getErrorString(); "@@END@@";']
    script = tmp / 'cmp.mos'
    script.write_text('\n'.join(mos) + '\n', encoding='utf-8')
    done = subprocess.run(['omc', script.name], cwd=tmp, capture_output=True, text=True, timeout=1800)
    stages = {m.group(1): m.group(2) for m in re.finditer(r'^"@@([\w-]+)@@"\n(.*?)^"@@END@@"$', done.stdout, re.S | re.M)}
    out = {'omc_returncode': done.returncode, 'stages': {k: scrub(v, tmp).strip() for k, v in stages.items()}, 'files': sorted(p.name for p in (tmp / 'cmp').iterdir())}
    f = tmp / 'delta_explicit' / 'linearized_model.mo'
    out['delta_explicit'] = {'value': delta_value(), 'file': scrub(f.read_text(encoding='utf-8'), tmp) if f.exists() else None}
    res = read_csv(tmp / 'cmp' / 'refcsv_res.csv')
    out['refcsv'] = {'rows': len(res['time']), 'time': res['time'], 'T': res['T'], 'heater': res['heater']}
    out['stderr'] = scrub(done.stderr, tmp)[-2000:]
    return out


def run_cmp2(tmp):
    """diffSimulationResults with tighter tolerances and with a worse result (tol4: a tolerance of 1e-4, switches up to 2.5 s late): can it tell the results apart?"""
    ev = MODELS / 'events/ThermoWhen.mo'
    (tmp / 'cmp2').mkdir(exist_ok=True)
    mos = [f'loadFile("{ev}"); getErrorString();', f'cd("{tmp / "cmp2"}");']
    for key, n, tol in (('ref', 200, '1e-10'), ('coarse', 30, '1e-10'), ('tol6', 200, '1e-6'), ('tol4', 200, '1e-4')):
        mos.append(f'simulate(ThermoWhen, startTime=0, stopTime=20000, numberOfIntervals={n}, tolerance={tol}, method="dassl", outputFormat="mat", fileNamePrefix="{key}"); getErrorString();')
    cases = [('coarse_rel1e-4', 'coarse', ', relTol=1e-4'), ('coarse_rel1e-5', 'coarse', ', relTol=1e-5'), ('coarse_rel1e-6', 'coarse', ', relTol=1e-6'), ('coarse_rel1e-6_mm1e-6', 'coarse', ', relTol=1e-6, relTolDiffMinMax=1e-6'),
             ('tol6_default', 'tol6', ''), ('tol4_default', 'tol4', ''), ('tol4_range1e-6', 'tol4', ', rangeDelta=1e-6'), ('tol4_range1e-6_rel1e-6', 'tol4', ', relTol=1e-6, relTolDiffMinMax=1e-6, rangeDelta=1e-6')]
    for tag, other, extra in cases:
        mos.append(f'"@@{tag}@@"; diffSimulationResults("ref_res.mat", "{other}_res.mat", "d_{tag}"{extra}); getErrorString(); "@@END@@";')
    script = tmp / 'cmp2.mos'
    script.write_text('\n'.join(mos) + '\n', encoding='utf-8')
    done = subprocess.run(['omc', script.name], cwd=tmp, capture_output=True, text=True, timeout=1800)
    stages = {m.group(1): m.group(2) for m in re.finditer(r'^"@@([\w-]+)@@"\n(.*?)^"@@END@@"$', done.stdout, re.S | re.M)}
    return {'omc_returncode': done.returncode, 'cases': {tag: {'args': extra, 'stdout': scrub(stages.get(tag, ''), tmp).strip()} for tag, _, extra in cases}, 'stderr': scrub(done.stderr, tmp)[-2000:]}


def main():
    work = Path(sys.argv[1]).resolve()
    group = sys.argv[2]
    assert str(work).startswith(str(ROOT)), 'the work folder must be inside the worktree'
    work.mkdir(parents=True, exist_ok=True)
    ver = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    assert '1.28.0-dev' in ver, ver
    out = {'omc': ver, 'group': group}
    out.update({'lin': run_lin, 'cmp': run_cmp, 'cmp2': run_cmp2}[group](work))
    (HERE / f'omc_probes_{group}.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', group)


if __name__ == '__main__':
    main()
