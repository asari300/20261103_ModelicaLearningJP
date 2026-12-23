"""Scratch driver (S196): the part of refresh_solver_om.fmu_part that does not need FMPy: build the 3 ThermalPlant FMUs with omc
(fmu_build) and write data/solver-om/fmu_description.csv from their modelDescription.xml and contents (describe).
The FMPy-based CSVs (fmu_error, fmu_tolerance, fmu_flags_swap) are not re-run. Also lists the files in resources/ and binaries/."""
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(sys.argv[1])  # 作業用のコピーの根（src/ と data/ をコピーした所）
sys.path.insert(0, str(HERE / 'src/Modelica/solver-experiments'))
sys.path.insert(0, str(HERE / 'src/Python/figures'))
import refresh_solver_om as som  # noqa: E402

omc = som.shutil.which('omc')
with tempfile.TemporaryDirectory() as tmp:
    folder = som.fmu_build(omc, tmp)
    fmus = {'ThermalPlant': folder / 'ThermalPlant.fmu', 'ThermalPlantCVODE': folder / 'ThermalPlantCVODE.fmu',
            'ThermalPlantTightCVODE': folder / 'ThermalPlantTightCVODE.fmu', 'ThermalNative': folder / 'ThermalNative.fmu'}
    desc = []
    for name, path in fmus.items():
        if name.startswith('ThermalNative'):
            root = ElementTree.parse(som.ROOT / 'src/C/thermal-fmu/modelDescription.xml').getroot()
            cs = root.find('CoSimulation')
            desc += [(name, 'fmiVersion', root.get('fmiVersion')), (name, 'generationTool', root.get('generationTool'))]
            desc += [(name, f'CoSimulation.{k}', v) for k, v in cs.attrib.items()]
        else:
            desc += [(name, k, v) for k, v in som.describe(path)]
    som.write_csv(som.OUT / 'fmu_description.csv', ('fmu', 'key', 'value'), [dict(zip(('fmu', 'key', 'value'), d)) for d in desc])
    for name in ('ThermalPlant', 'ThermalPlantCVODE'):
        names = zipfile.ZipFile(fmus[name]).namelist()
        print(name, len(names), 'entries;', [n for n in names if n.endswith('.json') or n.startswith('binaries/')][:6])
print('wrote', som.OUT / 'fmu_description.csv')
