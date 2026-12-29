#!/usr/bin/env python3
"""S262 audit: probes that the pages' claims need and the 19 models cannot answer (own mos files; omc_run.py is not changed).

4. ConnDoubleFix with the same temperature on both sources, and the system of problem L2-8-1 (ExerciseL281)
1. "つなぎ忘れで『足りない』と言われる形は、作れませんでした": a connector without a flow variable (probes/FlowlessOk.mo, FlowlessForgot.mo)
2. "BrokenAssert の最後の行は、5 に達した時刻を出力の間隔で切り下げた時刻": the Interval of BrokenAssert changed to 50, 100, 500, 1000, 2500 s
3. "TA の式を足しても 3・3 になる" (the candidates of Grow3): Grow3 with one extra equation for each of TA, TB, TW
Writes omc_probes.json.  Run with TMPDIR inside the worktree, with the CPU idle and no other omc.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MSL = '4.1.0'


def omc(mos_text, tmp):
    mos = Path(tmp) / 'p.mos'
    mos.write_text(mos_text, encoding='utf-8')
    done = subprocess.run(['omc', str(mos)], cwd=tmp, capture_output=True, text=True, timeout=600)
    return done.stdout.replace(str(ROOT), '<REPO>').replace(tmp, '<TMP>')


def last_time(csv_path):
    rows = Path(csv_path).read_text(encoding='utf-8').strip().splitlines()
    return rows[0], len(rows) - 1, float(rows[-1].split(',')[0])


def main():
    out = {}
    with tempfile.TemporaryDirectory(prefix='probe_') as tmp:
        # 1. connectors without flow
        for m in ('FlowlessOk', 'FlowlessForgot', 'ConnDoubleFixSame', 'ExerciseL281'):
            text = f'loadModel(Modelica, {{"{MSL}"}}); loadFile("{HERE / "probes" / (m + ".mo")}"); getErrorString();\ncheckModel({m});\ngetErrorString();\n' \
                   f'simulate({m}, stopTime=1, numberOfIntervals=1, tolerance=1e-10, method="dassl", outputFormat="csv", fileNamePrefix="{m}");\ngetErrorString();\ninstantiateModel({m});\n'
            out[m] = omc(text, tmp)
        # 2. the interval of the assertion model
        src = ROOT / 'src/Modelica/language-experiments/diag/BrokenAssert.mo'
        out['assert_interval'] = {}
        for interval in (50, 100, 200, 500, 1000, 2500):
            n = int(20000 / interval)
            text = f'loadModel(Modelica, {{"{MSL}"}}); loadFile("{src}"); getErrorString();\n' \
                   f'r := simulate(BrokenAssert, stopTime=20000, numberOfIntervals={n}, tolerance=1e-10, method="dassl", outputFormat="csv", fileNamePrefix="a{interval}");\n'
            o = omc(text, tmp)
            msg = re.search(r'violated at time ([0-9.]+)', o)
            hdr, rows, last = last_time(Path(tmp) / f'a{interval}_res.csv')
            out['assert_interval'][str(interval)] = {'rows': rows, 'last_time': last, 'message_time': float(msg.group(1)) if msg else None}
        # 3. Grow3 with one more equation, for each of TA, TB, TW
        grow3 = (ROOT / 'src/Modelica/language-experiments/diag/Grow3.mo').read_text(encoding='utf-8')
        out['grow3_plus'] = {}
        for var, eq in (('TA', 'TA = 5'), ('TB', 'CB * der(TB) = GWB * (TW - TB)'), ('TW', 'TW = 5')):
            name = f'Grow3Plus{var}'
            text = grow3.replace('model Grow3', f'model {name}').replace('end Grow3', f'end {name}').replace('  annotation(', f'  {eq};\n  annotation(', 1)
            (Path(tmp) / f'{name}.mo').write_text(text, encoding='utf-8')
            o = omc(f'loadModel(Modelica, {{"{MSL}"}}); loadFile("{Path(tmp) / (name + ".mo")}"); getErrorString();\ncheckModel({name});\ngetErrorString();\n'
                    f'simulate({name}, stopTime=20000, numberOfIntervals=100, tolerance=1e-10, method="dassl", outputFormat="csv", fileNamePrefix="{name}");\ngetErrorString();\n', tmp)
            out['grow3_plus'][var] = {'equation_added': eq, 'builds_and_runs': 'The simulation finished successfully' in o, 'failed_to_build': 'Failed to build' in o, 'errors': [l.strip() for l in o.splitlines() if 'Error' in l], 'warnings': sorted({re.sub(r'(: ).*', r'\1', l.strip())[:90] for l in o.splitlines() if 'Warning' in l})}
    (HERE / 'omc_probes.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('wrote omc_probes.json')


if __name__ == '__main__':
    sys.exit(main())
