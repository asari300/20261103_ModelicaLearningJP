import importlib.util
import shutil
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FMU = ROOT / 'data/cache/fmi-ssp/Feedthrough.fmu'
try:
    from fmpy import extract, read_model_description
    from fmpy.fmi2 import FMU2Slave
except ImportError:
    extract = None


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(extract and FMU.is_file(), 'requires FMPy and reference Feedthrough FMU')
class ModbusFMUTest(unittest.TestCase):
    def test_loopback_temperature_to_reference_fmu(self):
        adapter = load('adapters', 'src/Python/controls/adapters.py')
        loop = load('modbus', 'src/Python/controls/modbus_loopback.py')
        md = read_model_description(str(FMU))
        variables = {v.name: v for v in md.modelVariables}
        name = 'Float64_continuous_input'
        self.assertEqual(variables[name].causality, 'input')
        directory = extract(str(FMU))
        fmu = FMU2Slave(guid=md.guid, unzipDirectory=directory, modelIdentifier=md.coSimulation.modelIdentifier, instanceName='modbus_test')
        instantiated = False
        initialized = False
        try:
            fmu.instantiate(); instantiated = True
            fmu.setupExperiment(startTime=0)
            fmu.enterInitializationMode(); fmu.exitInitializationMode(); initialized = True
            with loop.Server(215) as server:
                adapter.map_fc03_temperature(lambda: loop.read_temperature(server.address),
                    lambda n, v: fmu.setReal([variables[n].valueReference], [v]), name, 'degC')
            fmu.doStep(currentCommunicationPoint=0, communicationStepSize=1)
            self.assertEqual(fmu.getReal([variables['Float64_continuous_output'].valueReference]), [21.5])
        finally:
            if instantiated:
                if initialized: fmu.terminate()
                fmu.freeInstance()
            shutil.rmtree(directory)
