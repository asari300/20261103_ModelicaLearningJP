"""Scratch driver (S196): the part of refresh_solver_fmu_types.main() that does not need FMPy:
export() (-> omc_export.csv) and describe() of the ME FMUs (-> me_description.csv). me_error / me_events / fmpy_solvers need FMPy and are not re-run."""
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(sys.argv[1])  # 作業用のコピーの根（src/ と data/ をコピーした所）
sys.path.insert(0, str(HERE / 'src/Modelica/solver-experiments'))
sys.path.insert(0, str(HERE / 'src/Python/figures'))
import refresh_solver_fmu_types as t  # noqa: E402

omc = shutil.which('omc')
t.OUT.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    folder = t.export(omc, tmp)
    desc = t.describe(folder / 'ThermalPlantME.fmu', 'ThermalPlantME') + t.describe(folder / 'RoomControlME.fmu', 'RoomControlME')
    if (folder / 'ThermalPlantMECS.fmu').is_file():
        desc += t.describe(folder / 'ThermalPlantMECS.fmu', 'ThermalPlantMECS')
    t.write_csv('me_description.csv', [dict(zip(('fmu', 'key', 'value'), d)) for d in desc])
print('done')
