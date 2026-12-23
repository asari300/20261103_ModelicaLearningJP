"""Run an independent native thermal FMU with an offline PID; never use on equipment."""
import csv
import math
from pathlib import Path
import shutil
import tempfile
from zipfile import ZipFile
from fmpy import read_model_description
from fmpy.fmi2 import FMU2Slave
from extended import PID

# 自前で作る 3 種だけを受け付ける: C 製（src/C/thermal-fmu）と Modelica 由来（src/Modelica/verify.mos の既定版・CVODE 版）
ACCEPTED = ('ThermalNative', 'ThermalPlant', 'ThermalPlantCVODE')
NAMES = ('TEnv', 'Q', 'T', 'C', 'G')

class ThermalFMU:
    def __init__(self, path, capacity=1000, conductance=10, initial=293.15, stop=3600):
        self.path = Path(path)
        self.capacity, self.conductance, self.initial, self.stop = capacity, conductance, initial, stop
        self.tmp = None
        self.fmu = None
        self.initialized = False
        self.time = 0

    def __enter__(self):
        self.tmp = tempfile.mkdtemp(prefix='thermal-fmu-')
        try:
            # Only this locally built archive is expected; reject traversal and links.
            with ZipFile(self.path) as archive:
                entries = archive.infolist()
                # Modelica 由来の FMU は sources/ を含むので項目数は多い。大きさの上限と重複・パスの検査は変えない
                if len(entries) > 2048 or sum(i.file_size for i in entries) > 10 * 1024 * 1024 or len({i.filename for i in entries}) != len(entries):
                    raise ValueError('unsafe FMU archive size or duplicate')
                for info in entries:
                    p = Path(info.filename)
                    if p.is_absolute() or '..' in p.parts or '\\' in info.filename or ((info.external_attr >> 16) & 0o170000) == 0o120000:
                        raise ValueError('unsafe FMU archive')
                archive.extractall(self.tmp)
            md = read_model_description(self.path, validate=True)
            if md.fmiVersion != '2.0' or not md.coSimulation or md.coSimulation.modelIdentifier not in ACCEPTED:
                raise ValueError(f'expected one of {ACCEPTED} as FMI2 CS')
            # 変数番号は FMU ごとに違う（S016、監査 13）。名前で引く
            refs = {v.name: v.valueReference for v in md.modelVariables}
            if not set(NAMES) <= set(refs):
                raise ValueError(f'FMU lacks variables {sorted(set(NAMES) - set(refs))}')
            self.vr = {name: refs[name] for name in NAMES}
            # Modelica 由来の FMU は初期温度をパラメータ T0 で受ける（状態 T の start は設定できない。S016）
            self.vr_initial = refs.get('T0', self.vr['T'])
            self.fmu = FMU2Slave(guid=md.guid, unzipDirectory=self.tmp, modelIdentifier=md.coSimulation.modelIdentifier, instanceName='plant', requireFunctions=False)
            self.fmu.instantiate()
            # 初期温度と C・G は FMI 2 の決まりどおり初期化モードの前に設定する。Modelica 由来の FMU は状態 T の start を
            # どちらの時点で設定しても使わなかった（S016 の CI run 42460275835 のログで初期の 2 K の差。42460129162 は最大差 1.42 K のみ）ので T0 を使う
            self.fmu.setReal([self.vr_initial, self.vr['C'], self.vr['G']], [self.initial, self.capacity, self.conductance])
            self.fmu.setupExperiment(startTime=0, stopTime=self.stop)
            self.fmu.enterInitializationMode()
            self.fmu.exitInitializationMode()
            self.initialized = True
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def temperature(self): return self.fmu.getReal([self.vr['T']])[0]
    def step(self, time, dt, ambient, power):
        if not all(math.isfinite(v) for v in (time, dt, ambient, power)) or time != self.time or dt <= 0 or time + dt > self.stop:
            raise ValueError('invalid or stale simulation time')
        self.fmu.setReal([self.vr['TEnv'], self.vr['Q']], [ambient, power])
        self.fmu.doStep(currentCommunicationPoint=time, communicationStepSize=dt)
        self.time += dt
    def __exit__(self, *args):
        try:
            if self.fmu is not None:
                try:
                    if self.initialized: self.fmu.terminate()
                finally: self.fmu.freeInstance()
        finally:
            if self.tmp: shutil.rmtree(self.tmp)


def control_power(pid, target_k, measured_k, dt, *, age):
    """The PID expects Celsius; its safe output is zero on stale/invalid input."""
    return 100 * pid.step(target_k - 273.15, measured_k - 273.15, dt, age=age)


def simulate_loop(path):
    """10 s ごとの PID で 3600 s 回し、(時刻, 温度, 加熱量, 次の温度) の行を返す。"""
    controller = PID(0.2, 0.0005)
    rows = []
    with ThermalFMU(path, initial=291.15, stop=3600) as plant:
        for t in range(0, 3600, 10):
            temp = plant.temperature()
            power = control_power(controller, 295.15, temp, 10, age=0)
            plant.step(t, 10, 283.15, power)
            rows.append((t, temp, power, plant.temperature()))
    return rows


def run(path, output):
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    rows = simulate_loop(path)
    with (output / 'thermal_closed_loop.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(('time_s','temperature_K','power_W','next_temperature_K')); w.writerows(rows)
    pts = ' '.join(f'{40+t/3600*520:.2f},{250-(temp-280)*5:.2f}' for t,temp,_,_ in rows)
    (output / 'thermal_closed_loop.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="300" viewBox="0 0 600 300"><rect width="600" height="300" fill="white"/><text x="40" y="25">Room temperature (K), time 0–3600 s</text><path d="M40 40 V250 H560" fill="none" stroke="black"/><polyline points="{pts}" fill="none" stroke="blue"/></svg>\n')
    print(f'final_K={rows[-1][3]:.6f} energy_J={sum(r[2]*10 for r in rows):.6f} max_power_W={max(r[2] for r in rows):.6f}')

if __name__ == '__main__':
    import sys
    run(sys.argv[1], sys.argv[2])
