import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

class ControlsTests(unittest.TestCase):
    def test_pid_antiwindup_and_modes(self):
        c = load('extended', 'src/Python/controls/extended.py')
        pid = c.PID(2, 1)
        for _ in range(30):
            self.assertEqual(pid.step(20, 10, 1), 1)
        self.assertEqual(pid.integral, 0)
        self.assertEqual(pid.step(20, 10, 1, mode='manual', manual=.4), .4)
        self.assertEqual(pid.step(20, 10, 1, age=11), 0)
        self.assertEqual(pid.step(float('nan'), 10, 1), 0)
        self.assertEqual(pid.step(20, 10, 1, mode='invalid'), 0)

    def test_state_machine_mpc(self):
        c = load('extended', 'src/Python/controls/extended.py')
        s = c.Thermostat(19, 21)
        self.assertEqual([s.step(t) for t in (18, 20, 22, 20)], [1, 1, 0, 0])
        self.assertEqual(c.mpc(18, 20, 1, 0, 1), 1)
        self.assertEqual(c.mpc(22, 20, 1, 0, 1), 0)

    def test_byte_order_and_mapping(self):
        c = load('extended', 'src/Python/controls/extended.py')
        self.assertEqual(c.float_registers(1.0), (0x3f80, 0))
        self.assertEqual(c.registers_float((0, 0x3f80), word_swap=True), 1.0)
        self.assertEqual(c.mock_point('bacnet', 'analogInput:1', 21), 21)
        with self.assertRaises(ValueError): c.mock_point('knx', '1/2/3', 999)
        with self.assertRaises(ValueError): c.mock_point('bacnet', 'other', 21)

    def test_timeout_backoff_stale_safe_and_reconnect(self):
        c = load('extended', 'src/Python/controls/extended.py')
        link = c.RetryLink([TimeoutError(), 20])
        self.assertIsNone(link.poll(0))
        self.assertIsNone(link.poll(.5))
        self.assertEqual(link.poll(1), 20)
        self.assertEqual(link.read(2, 2), 20)
        self.assertIsNone(link.read(4, 2))

    def test_plant_adapter_and_control_loop(self):
        c = load('extended', 'src/Python/controls/extended.py')
        plant = c.MockPlant(18, 100, 0)
        self.assertEqual(c.control_step(plant, c.PID(1, 0), 20, 1), 1)
        self.assertAlmostEqual(plant.temperature, 19)

if __name__ == '__main__': unittest.main()
