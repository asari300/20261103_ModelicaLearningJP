"""Official Feedthrough FMU as a signal path, NOT a thermal plant FMU."""
import shutil
import sys
from fmpy import extract, read_model_description
from fmpy.fmi2 import FMU2Slave
from extended import PID, MockPlant


def run(path):
    md = read_model_description(path)
    if md.fmiVersion != '2.0' or not md.coSimulation:
        raise ValueError('FMI 2 Co-Simulation required')
    variables = {v.name: v for v in md.modelVariables}
    inp = variables['Float64_continuous_input'].valueReference
    out = variables['Float64_continuous_output'].valueReference
    directory = extract(path)
    fmu = None
    initialized = False
    try:
        fmu = FMU2Slave(guid=md.guid, unzipDirectory=directory,
                        modelIdentifier=md.coSimulation.modelIdentifier,
                        instanceName='signal')
        fmu.instantiate()
        fmu.setupExperiment(startTime=0)
        fmu.enterInitializationMode()
        fmu.exitInitializationMode()
        initialized = True
        plant = MockPlant(18, 100, 0)
        fmu.setReal([inp], [plant.read_temperature()])
        fmu.doStep(currentCommunicationPoint=0, communicationStepSize=1)
        measured = fmu.getReal([out])[0]
        output = PID(1, 0).step(20, measured, 1)
        plant.advance(output, 1)
        print(f'FMU={measured:.1f} C output={output:.1f} mock_plant={plant.temperature:.1f} C')
    finally:
        if fmu is not None:
            if initialized:
                fmu.terminate()
            fmu.freeInstance()
        shutil.rmtree(directory)


if __name__ == '__main__':
    run(sys.argv[1])
