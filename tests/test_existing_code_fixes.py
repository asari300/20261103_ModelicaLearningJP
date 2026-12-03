"""S105: 既存コードの後始末。先に落ちる試験を書き、直して通した。

FMU の呼び出しは偽のオブジェクトで確かめる（実 FMU は CI の fmi ジョブ、Rust は rust ジョブ）。
FMI 2.0.5 の根拠: common_api の fmi2Terminate は fmi2Error・fmi2Fatal の後を認めず、co-simulation_api の
状態表と終了の擬似コードは fmi2Fatal の後の fmi2FreeInstance も認めない（fmi2Error の後は認める）。
"""
import importlib.util
import os
import socket
import struct
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Modelica'))
sys.path.insert(0, str(ROOT / 'src/Python/controls'))

import model_counts as mc  # noqa: E402


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ModelCounts(unittest.TestCase):
    def test_output_is_an_unknown(self):
        plant = (ROOT / 'src/Modelica/ThermalPlant/ThermalPlant.mo').read_text(encoding='utf-8')
        c = mc.count_model(plant)
        self.assertEqual(c['unknowns'], ['T'])
        self.assertEqual(c['equations'], 1)
        self.assertEqual(c['parameters'], ['C', 'G', 'T0'])


class FmuBridgeShutdown(unittest.TestCase):
    """fmu_bridge.run の後始末を、偽の FMU2Slave で確かめる。"""

    class FmiError(Exception):
        def __init__(self, status):
            super().__init__(f'status {status}')
            self.status = status                       # FMPy の FMICallException と同じ名前

    def run_bridge(self, fail_at=None, status=3):
        calls, error = [], self.FmiError

        class Slave:
            def __init__(self, **kwargs):
                calls.append('new')

            def __getattr__(self, name):
                def call(*args, **kwargs):
                    calls.append(name)
                    if name == fail_at:
                        raise error(status)
                    return [20.0] if name == 'getReal' else None
                return call

        with tempfile.TemporaryDirectory() as d:
            variables = [types.SimpleNamespace(name=n, valueReference=i) for i, n in enumerate(('Float64_continuous_input', 'Float64_continuous_output'))]
            md = types.SimpleNamespace(fmiVersion='2.0', guid='g', modelVariables=variables,
                                       coSimulation=types.SimpleNamespace(modelIdentifier='m'))
            fmpy = types.ModuleType('fmpy')
            fmpy.extract, fmpy.read_model_description = (lambda path: tempfile.mkdtemp(dir=d)), (lambda path: md)
            fmi2 = types.ModuleType('fmpy.fmi2')
            fmi2.FMU2Slave = Slave
            with mock.patch.dict(sys.modules, {'fmpy': fmpy, 'fmpy.fmi2': fmi2}):
                bridge = load('fmu_bridge_under_test', 'src/Python/controls/fmu_bridge.py')
                try:
                    with mock.patch('builtins.print'):
                        bridge.run('x.fmu')
                except self.FmiError:
                    pass
        return calls

    def test_success_terminates_then_frees(self):
        calls = self.run_bridge()
        self.assertEqual(calls[-2:], ['terminate', 'freeInstance'])
        self.assertLess(calls.index('getReal'), calls.index('terminate'))

    def test_error_in_do_step_skips_terminate_but_frees(self):
        calls = self.run_bridge('doStep', 3)
        self.assertNotIn('terminate', calls)
        self.assertEqual(calls[-1], 'freeInstance')

    def test_fatal_in_do_step_calls_nothing_more(self):
        calls = self.run_bridge('doStep', 4)
        self.assertEqual(calls[-1], 'doStep')

    def test_error_during_initialization_skips_terminate(self):
        calls = self.run_bridge('exitInitializationMode', 3)
        self.assertNotIn('terminate', calls)


class Dpt9Invalid(unittest.TestCase):
    def setUp(self):
        self.m = load('adapters_dpt9', 'src/Python/controls/adapters.py')

    def test_7fff_is_invalid_data(self):
        with self.assertRaises(ValueError):
            self.m.decode_dpt9(bytes.fromhex('7fff'))

    def test_largest_valid_value_is_7ffe(self):
        self.assertEqual(self.m.encode_dpt9(670433.28), bytes.fromhex('7ffe'))
        self.assertEqual(self.m.decode_dpt9(bytes.fromhex('7ffe')), 670433.28)
        with self.assertRaises(ValueError):
            self.m.encode_dpt9(670760.96)

    def test_9_001_lower_limit_is_minus_273(self):
        self.assertAlmostEqual(self.m.decode_dpt9(self.m.encode_dpt9(-273)), -273.0, delta=0.05)
        with self.assertRaises(ValueError):
            self.m.encode_dpt9(-273.01)


class MockAnalogOutputLimits(unittest.TestCase):
    def setUp(self):
        self.point = load('adapters_bacnet', 'src/Python/controls/adapters.py').MockAnalogOutput('1')

    def test_priority_and_value_limits(self):
        for priority in (0, 17, True, 1.0, '8'):
            with self.subTest(priority=priority), self.assertRaises(ValueError):
                self.point.write(priority, 0.5, '1')
        for value in (-0.1, 1.1, True, float('nan')):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.point.write(8, value, '1')
        self.assertEqual(self.point.slots, {})

    def test_all_slots_empty_returns_the_relinquish_default(self):
        self.assertEqual(self.point.value(), 0.0)
        m = load('adapters_bacnet2', 'src/Python/controls/adapters.py')
        point = m.MockAnalogOutput('1', relinquish_default=0.25)
        self.assertEqual(point.value(), 0.25)
        point.write(8, 0.5, '1')
        point.write(8, None, '1')
        self.assertEqual(point.value(), 0.25)
        with self.assertRaises(ValueError):
            m.MockAnalogOutput('1', relinquish_default=2)


class ModbusLoopbackLongRequest(unittest.TestCase):
    def exchange(self, frame):
        m = load('modbus_loopback_long', 'src/Python/controls/modbus_loopback.py')
        with m.Server(215) as server, socket.create_connection(server.address, timeout=2) as sock:
            sock.sendall(frame)
            try:
                return sock.recv(64)
            except socket.timeout:
                return None

    def test_fc16_longer_than_six_gets_exception_01(self):
        # FC16 で 0 番地に 1 語を書く: PDU 8 バイト、長さの欄 9
        request = struct.pack('>HHHBBHHBH', 1, 0, 9, 1, 16, 0, 1, 2, 7)
        self.assertEqual(self.exchange(request), struct.pack('>HHHBBB', 1, 0, 3, 1, 0x90, 1))

    def test_fc03_read_still_works_and_other_addresses_get_exception_02(self):
        self.assertEqual(self.exchange(struct.pack('>HHHBBHH', 1, 0, 6, 1, 3, 0, 1)), struct.pack('>HHHBBBH', 1, 0, 5, 1, 3, 2, 215))
        self.assertEqual(self.exchange(struct.pack('>HHHBBHH', 1, 0, 6, 1, 3, 1, 1)), struct.pack('>HHHBBB', 1, 0, 3, 1, 0x83, 2))

    def test_wrong_protocol_id_stays_silent(self):
        self.assertEqual(self.exchange(struct.pack('>HHHBBHH', 1, 1, 6, 1, 3, 0, 1)), b'')


class SspBuildIsReproducible(unittest.TestCase):
    def test_same_bytes_whatever_the_file_times(self):
        build = load('build_ssp_under_test', 'src/Python/ssp/build_ssp.py')
        with tempfile.TemporaryDirectory() as d:
            src, cache = Path(d, 'src'), Path(d, 'cache')
            for name in build.FILES:
                if not name.endswith('.fmu'):
                    Path(src, name).parent.mkdir(parents=True, exist_ok=True)
                    Path(src, name).write_bytes(b'<x>' + name.encode() + b'</x>\n')
            cache.mkdir()
            (cache / 'Feedthrough.fmu').write_bytes(b'PK-not-a-real-fmu')
            out = []
            for mtime in (1_700_000_000, 1_800_000_000):
                for p in list(src.rglob('*')) + list(cache.iterdir()):
                    if p.is_file():
                        os.utime(p, (mtime, mtime))
                with mock.patch.object(build, 'HERE', src), mock.patch.object(build, 'CACHE', cache):
                    build.build(Path(d, f'{mtime}.ssp'))
                out.append(Path(d, f'{mtime}.ssp').read_bytes())
            self.assertEqual(out[0], out[1])
            with zipfile.ZipFile(Path(d, '1700000000.ssp')) as z:
                self.assertEqual({i.date_time for i in z.infolist()}, {(1980, 1, 1, 0, 0, 0)})
                self.assertEqual(z.namelist(), list(build.FILES))


class VerifyResultsDocstring(unittest.TestCase):
    def test_theoretical_max_difference_matches_the_recurrence(self):
        import math
        vr = load('verify_results_doc', 'src/Modelica/verify_results.py')
        c, g, t_env, q, t0, t_eq = vr.FMU_CASE
        euler, worst = t0, 0.0
        for k in range(1, 601):
            euler += (g * (t_env - euler) + q) / c
            worst = max(worst, abs(euler - (t_eq + (t0 - t_eq) * math.exp(-k * g / c))))
        self.assertEqual(f'{worst:.4f}', '0.0924')
        self.assertIn('約 0.0924 K', vr.check_fmu.__doc__)


if __name__ == '__main__':
    unittest.main()
