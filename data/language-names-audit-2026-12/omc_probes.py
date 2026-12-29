#!/usr/bin/env python3
"""S267 audit: probes that the pages' claims need and the models of the share cannot answer (own mos files; omc_run.py is not changed).

1. flat: the flattened equations (instantiateModel) of the room models, to read which `site.Tout` each room uses
2. DeclNoConstr: a declaration modifier (G = 80) without a constrainedby clause: does it stay after a redeclare? (spec 7.3.2: yes)
3. ConstrAccessInside: Room reads wall.k, which the constraining type Layer does not have (default wall Insulated, then redeclared to Plain)
4. ImportsStar: two `.*` imports with the same name, used / not used; two qualified imports with the same name, not used
5. EachForms: redeclare of an array of rooms without each, `redeclare each final`, `redeclare final each`, `redeclare final` on a scalar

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
EXP = ROOT / 'src/Modelica/language-experiments/names'


def omc(mos_text, tmp):
    mos = Path(tmp) / 'p.mos'
    mos.write_text(mos_text, encoding='utf-8')
    done = subprocess.run(['omc', str(mos)], cwd=tmp, capture_output=True, text=True, timeout=600)
    text = done.stdout + done.stderr
    text = re.sub(r'/home/[^/\s]+/\.openmodelica/libraries/', '<OMLIB>/', text)      # the library folder of the user (not written to the record)
    return re.sub(r"\[/(?:var|opt|usr)/[^\]\n]*?:writable\]", "[<OMC-SRC>:writable]", text.replace(str(ROOT), '<REPO>').replace(tmp, '<TMP>'))


def simulate_mos(path, cls, stop, n):
    return (f'loadModel(Modelica, {{"{MSL}"}}); loadFile("{path}"); getErrorString();\ncheckModel({cls});\ngetErrorString();\n'
            f'simulate({cls}, stopTime={stop}, numberOfIntervals={n}, tolerance=1e-10, method="dassl", outputFormat="csv", fileNamePrefix="r");\ngetErrorString();\n')


def last_row(csv_path):
    rows = Path(csv_path).read_text(encoding='utf-8').strip().splitlines()
    head = [h.strip('"') for h in rows[0].split(',')]
    return dict(zip(head, [float(x) for x in rows[-1].split(',')]))


def main():
    out = {}
    with tempfile.TemporaryDirectory(prefix='probe_') as tmp:
        # 1. flattened equations of the room models
        out['flat'] = {}
        for cls, src in (('InnerLab.Nested', 'InnerLab'), ('InnerLab.InnerOuterBare', 'InnerLab'), ('InnerLab.InnerOuterOffset', 'InnerLab'), ('InnerLab.DeclModifier', 'InnerLab'),
                         ('InnerLab.ConstrModifier', 'InnerLab'), ('InnerLab.EachWall', 'InnerLab'), ('InnerLab.Redeclared', 'InnerLab'), ('NoInner.Use', 'NoInner')):
            text = f'loadModel(Modelica, {{"{MSL}"}}); loadFile("{EXP / (src + ".mo")}"); getErrorString();\ninstantiateModel({cls});\ngetErrorString();\n'
            out['flat'][cls] = omc(text, tmp)
        # 2-5. probes
        for name, cls_list in (('FinalEach', ['FinalEach.Use']), ('DeclNoConstr', ['DeclNoConstr.Use']), ('ConstrAccessInside', ['ConstrAccessInside.UseDefault', 'ConstrAccessInside.UsePlain']),
                               ('ImportsStar', ['ImportsStar.StarUnused', 'ImportsStar.StarUsed', 'ImportsStar.QualifiedUnused']),
                               ('EachForms', ['EachForms.NoEach', 'EachForms.EachFinal', 'EachForms.ScalarFinal'])):
            for cls in cls_list:
                big = name in ('DeclNoConstr', 'ConstrAccessInside', 'EachForms', 'FinalEach')
                text = simulate_mos(HERE / 'probes' / f'{name}.mo', cls, 10000 if big else 1, 100 if big else 1)
                text += f'instantiateModel({cls});\ngetErrorString();\n'
                o = omc(text, tmp)
                csv_path = Path(tmp) / 'r_res.csv'
                entry = {'omc_output': o, 'has_result': csv_path.is_file()}
                if csv_path.is_file():
                    entry['last_row'] = last_row(csv_path)
                    csv_path.unlink()
                out[cls] = entry
    (HERE / 'omc_probes.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('wrote omc_probes.json')


if __name__ == '__main__':
    sys.exit(main())
