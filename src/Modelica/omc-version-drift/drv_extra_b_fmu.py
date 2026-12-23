"""Scratch driver (S196): the FMU part of refresh_optimization_extra_b.py, with FMI 2.0 and 3.0 built in separate folders.
The original builds both into one folder and reads next(glob('*.fmu')); with 1.28.0-dev the FMI 3.0 export succeeds
and overwrites the 2.0 file, so the original stops with 'C not in modelDescription.xml'.
Writes data/optimization-extra-b/omc_tunable_probe.csv (FMI 2.0, same columns) and omc_fmi3_export.csv (request, result, plus the FMI 3.0 variabilities)."""
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(sys.argv[1])  # 作業用のコピーの根（src/ と data/ をコピーした所）
sys.path.insert(0, str(HERE / 'src/Modelica/optimization-experiments'))
import refresh_optimization_extra_b as b  # noqa: E402

om = b.om
omc = shutil.which('omc')
with tempfile.TemporaryDirectory() as tmp:
    out = {}
    for ver in ('2.0', '3.0'):
        folder = Path(tmp) / ver
        folder.mkdir()
        mos = folder / 'b.mos'
        mos.write_text(f'loadFile("{b.MODEL}"); getErrorString();\n'
                       f'buildModelFMU({b.PKG}.TunableProbe, version="{ver}", fmuType="cs"); getErrorString();\n', encoding='utf-8')
        log = om.omc_run(omc, mos, folder)
        fmu = next(folder.glob('*.fmu'), None)
        out[ver] = (fmu, log)
        print(ver, 'fmu:', fmu.name if fmu else None)
        print(log[-600:])
    fmu2 = out['2.0'][0]
    xml = zipfile.ZipFile(fmu2).read('modelDescription.xml').decode()
    rows = []
    for name, how in (('C', 'parameter C = 1000'), ('G', 'parameter G = 10'), ('Gx', 'annotation(Evaluate = false)'), ('G2', 'G2 = 2*G (depends on a parameter)'),
                      ('Gy', 'fixed = false (initial equation)'), ('n', 'Integer parameter')):
        m = re.search(r'<ScalarVariable\s+name="' + re.escape(name) + r'"(.*?)>', xml, re.S)
        if m is None:
            rows.append((how, name, '(not in modelDescription.xml)', ''))
            continue
        v = re.search(r'variability="(\w+)"', m.group(1))
        c = re.search(r'causality="(\w+)"', m.group(1))
        rows.append((how, name, c.group(1) if c else '', v.group(1) if v else ''))
    b.OUT.mkdir(parents=True, exist_ok=True)
    b.write_csv('omc_tunable_probe.csv', ('written as', 'name', 'causality', 'variability'), rows)
    fmu3, log3 = out['3.0']
    msg = re.search(r'"(Error: [^"]*)"', log3)
    if fmu3 is not None:
        x3 = zipfile.ZipFile(fmu3).read('modelDescription.xml').decode()
        res = f'FMU written ({fmu3.name}); fmiVersion=' + (re.search(r'fmiVersion="([^"]+)"', x3).group(1))
        for name in ('C', 'G', 'Gx', 'G2', 'Gy', 'n'):
            m = re.search(r'<(?:Float64|Int32)\s+name="' + re.escape(name) + r'"([^>]*)>', x3, re.S)
            v = re.search(r'variability="(\w+)"', m.group(1)) if m else None
            res += f'; {name}={v.group(1) if v else ("-" if m else "absent")}'
    else:
        res = msg.group(1).strip() if msg else 'no error message found'
    b.write_csv('omc_fmi3_export.csv', ('request', 'result'), [('buildModelFMU(version="3.0")', res)])
    print(res)
