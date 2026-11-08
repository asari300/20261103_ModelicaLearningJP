import importlib.util
import json
import math
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

class AdapterTests(unittest.TestCase):
    def test_knx_temperature_codec(self):
        mod = load('codec', 'src/Python/controls/adapters.py')
        self.assertEqual(mod.encode_dpt9(20), bytes.fromhex('07d0'))
        self.assertEqual(mod.decode_dpt9(bytes.fromhex('87d0')), -0.48)
        self.assertAlmostEqual(mod.decode_dpt9(mod.encode_dpt9(-20)), -20)
        with self.assertRaises(ValueError): mod.encode_dpt9(float('nan'))
        with self.assertRaises(ValueError): mod.decode_dpt9(b'\x00')

    def test_modbus_to_fmu_map(self):
        mod = load('codec', 'src/Python/controls/adapters.py')
        loop = load('loop', 'src/Python/controls/modbus_loopback.py')
        values = {}
        with loop.Server(65526) as server:
            mod.map_fc03_temperature(lambda: loop.read_temperature(server.address), lambda name, value: values.update({name: value}), 'T', 'K')
        self.assertAlmostEqual(values['T'], 272.15)
        with self.assertRaises(ValueError): mod.map_fc03_temperature(lambda: math.nan, lambda *_: None, 'T', 'K')
        with self.assertRaises(ValueError): mod.map_fc03_temperature(lambda: 1, lambda *_: None, 'T', 'watts')

    def test_bacnet_mock_unit_and_priority(self):
        mod = load('codec', 'src/Python/controls/adapters.py')
        point = mod.MockAnalogOutput('1')
        point.write(8, 0.4, '1')
        point.write(4, 0.8, '1')
        self.assertEqual(point.value(), 0.8)
        point.write(4, None, '1')
        self.assertEqual(point.value(), 0.4)
        with self.assertRaises(ValueError): point.write(3, 0.5, 'K')
