"""Optional dependency integration: actual loopback datagrams, no hardware."""
import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src' / 'Python' / 'controls'))
try:
    import protocol_loopback as p
except ModuleNotFoundError:
    p = None


class LoopbackTests(unittest.TestCase):
    def test_bacnet_rejects_non_loopback_destinations(self):
        self.assertIsNotNone(p, 'protocol loopback module missing')
        self.assertEqual(p._loopback_destination('127.0.0.1:47821'), '127.0.0.1:47821')
        for address in ('127.0.0.2:47821', '192.0.2.1:47821', '255.255.255.255:47821'):
            with self.assertRaises(ValueError):
                p._loopback_destination(address)
        from bacpypes3.pdu import PDU, LocalBroadcast
        for destination in (p.IPv4Address('192.0.2.1:47821'), LocalBroadcast()):
            with self.assertRaises(ValueError):
                asyncio.run(p._guarded_indication(None, PDU(destination=destination)))

    def test_bacnet_loopback_does_not_need_fixed_ports(self):
        # A parallel run (another worktree) may hold the old fixed ports 47821/47822.
        self.assertIsNotNone(p, 'protocol loopback module missing')
        import socket
        held = []
        try:
            for port in (47821, 47822):
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                try:
                    s.bind(('127.0.0.1', port))
                    held.append(s)
                except OSError:
                    s.close()  # someone else already holds it: exactly the situation under test
            self.assertAlmostEqual(asyncio.run(p.bacnet_demo()), 21.5)
        finally:
            for s in held:
                s.close()

    def test_bacnet_read_property_loopback(self):
        self.assertIsNotNone(p, 'protocol loopback module missing')
        self.assertAlmostEqual(asyncio.run(p.bacnet_demo()), 21.5)

    def test_knx_tunnel_loopback(self):
        self.assertIsNotNone(p, 'protocol loopback module missing')
        self.assertAlmostEqual(asyncio.run(p.knx_demo()), 21.5)

    def test_timeout_and_fresh_sample_safety(self):
        self.assertIsNotNone(p, 'protocol loopback module missing')
        async def run():
            with self.assertRaises(TimeoutError):
                await p.knx_timeout_demo()
        asyncio.run(run())
        from extended import PID
        control = PID(kp=1, ki=0)
        self.assertEqual(control.step(24, 21.5, 1, age=11, mode='auto'), 0)
        self.assertEqual(control.step(24, 21.5, 1, age=0, mode='manual', manual=.4), .4)
        self.assertEqual(control.step(24, 21.5, 1, age=0, mode='auto'), 1)
        self.assertEqual(control.step(24, float('nan'), 1, age=0, mode='manual'), 0)

    def test_reconnect_and_fmu_mapping(self):
        self.assertIsNotNone(p, 'protocol loopback module missing')
        self.assertAlmostEqual(asyncio.run(p.knx_demo()), 21.5)
        self.assertAlmostEqual(asyncio.run(p.knx_demo()), 21.5)
        values = {}
        p.map_fc03_temperature(lambda: 21.5, values.__setitem__, 'T', 'K')
        self.assertAlmostEqual(values['T'], 294.65)
        with self.assertRaises(ValueError):
            p.map_fc03_temperature(lambda: True, values.__setitem__, 'T', 'K')
        with self.assertRaises(ValueError):
            p.map_fc03_temperature(lambda: 21.5, values.__setitem__, 'T', 'F')

    def test_knx_reconnect_same_emulator(self):
        async def exercise():
            loop = asyncio.get_running_loop()
            server, client = p._socket(), p._socket()
            task = asyncio.create_task(p._knx_server(server))
            try:
                addr = server.getsockname()
                hpai = p.HPAI(*client.getsockname())
                for _ in range(2):
                    await loop.sock_sendto(client, p._packet(p.ConnectRequest(hpai, hpai)), addr)
                    raw, source = await asyncio.wait_for(loop.sock_recvfrom(client, 2048), 1)
                    self.assertEqual(source, addr)
                    response, rest = p.KNXIPFrame.from_knx(raw)
                    self.assertFalse(rest)
                    self.assertIsInstance(response.body, p.ConnectResponse)
                    self.assertEqual(response.body.status_code, p.ErrorCode.E_NO_ERROR)
            finally:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                client.close()
                server.close()
        asyncio.run(exercise())

    def test_priority_mock(self):
        from adapters import MockAnalogOutput
        out = MockAnalogOutput('1')
        out.write(8, .4, '1')
        out.write(4, .8, '1')
        self.assertEqual(out.value(), .8)
        out.write(4, None, '1')
        self.assertEqual(out.value(), .4)
        with self.assertRaises(ValueError):
            out.write(8, True, '1')
        with self.assertRaises(ValueError):
            out.write(0, .4, '1')
        with self.assertRaises(ValueError):
            out.write(8, .4, 'degC')
