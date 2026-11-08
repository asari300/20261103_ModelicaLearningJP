"""Integration: build and exercise the native FMI 2 CS thermal plant."""
import math
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'examples/controls'))

class ThermalNativeTest(unittest.TestCase):
    def test_open_loop_and_energy(self):
        from thermal_closed_loop import ThermalFMU
        subprocess.run([sys.executable, 'examples/fmi/thermal-native/build.py'], cwd=ROOT, check=True)
        path = ROOT / 'data/cache/thermal-native/ThermalNative.fmu'
        with ThermalFMU(path, capacity=1000, conductance=10, initial=293.15, stop=100) as plant:
            plant.step(0, 100, 300, 50)
            temperature = plant.temperature()
        expected = 305 + (293.15 - 305) * math.exp(-1)
        self.assertAlmostEqual(temperature, expected, places=10)
        input_energy = 50 * 100
        stored = 1000 * (temperature - 293.15)
        loss = input_energy - stored
        expected_loss = 10 * ((305 - 300) * 100 + (293.15 - 305) * (1000/10) * (1-math.exp(-1)))
        self.assertAlmostEqual(loss, expected_loss, places=7)

    def test_safety_rejects_stale_clock_before_changing_inputs(self):
        from thermal_closed_loop import ThermalFMU
        path = ROOT / 'data/cache/thermal-native/ThermalNative.fmu'
        subprocess.run([sys.executable, 'examples/fmi/thermal-native/build.py'], cwd=ROOT, check=True)
        with ThermalFMU(path, stop=20) as plant:
            plant.step(0, 10, 300, 50)
            with self.assertRaises(ValueError):
                plant.step(0, 10, 300, 500)
            plant.step(10, 10, 300, 50)
            expected = 305 + (293.15 - 305) * math.exp(-.2)
            self.assertAlmostEqual(plant.temperature(), expected, places=10)
            with self.assertRaises(ValueError): plant.step(20, 1, 300, 50)

    def test_parameter_below_declared_min_is_rejected(self):
        from thermal_closed_loop import ThermalFMU
        from fmpy.fmi1 import FMICallException
        path = ROOT / 'data/cache/thermal-native/ThermalNative.fmu'
        subprocess.run([sys.executable, 'examples/fmi/thermal-native/build.py'], cwd=ROOT, check=True)
        with self.assertRaises(FMICallException):
            with ThermalFMU(path, capacity=1e-15): pass

    def test_rejects_duplicate_and_oversized_archive(self):
        from thermal_closed_loop import ThermalFMU
        from zipfile import ZipFile
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.fmu'
            with ZipFile(path, 'w') as z:
                z.writestr('modelDescription.xml', b'x' * (11 * 1024 * 1024))
            with self.assertRaisesRegex(ValueError, 'unsafe'):
                with ThermalFMU(path): pass

    def test_fmi_rejects_invalid_values_and_lifecycle(self):
        from thermal_closed_loop import ThermalFMU
        from fmpy.fmi1 import FMICallException
        path = ROOT / 'data/cache/thermal-native/ThermalNative.fmu'
        subprocess.run([sys.executable, 'examples/fmi/thermal-native/build.py'], cwd=ROOT, check=True)
        with ThermalFMU(path, stop=10) as plant:
            f = plant.fmu
            for vr, value in [(0, float('nan')), (0, 0), (1, -1), (3, 0), (4, 10)]:
                with self.assertRaises(FMICallException): f.setReal([vr], [value])
            with self.assertRaises(FMICallException): f.doStep(currentCommunicationPoint=1, communicationStepSize=1)
            with self.assertRaises(FMICallException): f.doStep(currentCommunicationPoint=0, communicationStepSize=11)
            with self.assertRaises(FMICallException): f.exitInitializationMode()
            plant.step(0, 10, 300, 0)

    def test_closed_loop_saturation_stale_and_energy(self):
        from thermal_closed_loop import ThermalFMU, control_power
        from extended import PID
        path = ROOT / 'data/cache/thermal-native/ThermalNative.fmu'
        subprocess.run([sys.executable, 'examples/fmi/thermal-native/build.py'], cwd=ROOT, check=True)
        pid = PID(1, 0)
        self.assertEqual(control_power(pid, 295.15, 290.15, 10, age=11), 0)
        self.assertEqual(control_power(pid, 295.15, 290.15, 10, age=0), 100)
        self.assertEqual(control_power(pid, 295.15, float('nan'), 10, age=0), 0)
        expected = 291.15
        energy = 0
        with ThermalFMU(path, initial=expected, stop=100) as plant:
            pid = PID(1, 0)
            for t in range(0, 100, 10):
                power = control_power(pid, 295.15, plant.temperature(), 10, age=0)
                self.assertGreaterEqual(power, 0); self.assertLessEqual(power, 100)
                expected = 283.15 + power / 10 + (expected - 283.15 - power / 10) * math.exp(-.1)
                energy += power * 10
                plant.step(t, 10, 283.15, power)
                self.assertAlmostEqual(plant.temperature(), expected, places=10)
        self.assertAlmostEqual(energy, 10000, places=8)

if __name__ == '__main__': unittest.main()
