import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('modbus_loopback', Path(__file__).resolve().parents[1] / 'src/Python/controls/modbus_loopback.py')

class ModbusLoopbackTests(unittest.TestCase):
    def test_real_tcp_read_and_reconnect(self):
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        with m.Server(215) as server:
            self.assertEqual(m.read_temperature(server.address), 21.5)
            self.assertEqual(m.read_temperature(server.address), 21.5)

    def test_refuse_remote_address(self):
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        with self.assertRaises(ValueError): m.read_temperature(('192.0.2.1', 502))

if __name__ == '__main__': unittest.main()
