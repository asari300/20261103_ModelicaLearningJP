import unittest
from examples.controls.local import Controller, heat_exchange

class IntegrationTests(unittest.TestCase):
    def test_safe_stale_and_manual(self):
        c = Controller()
        self.assertEqual(c.output(20, 21, age=0, mode="auto"), 1.0)
        self.assertEqual(c.output(20, 21, age=11, mode="auto"), 0.0)
        self.assertEqual(c.output(20, 21, age=0, mode="manual", manual=.3), .3)
        self.assertEqual(c.output(float("nan"), 21, age=0, mode="auto"), 0.0)

    def test_register_encoding(self):
        from examples.controls.local import encode_temperature, decode_temperature
        self.assertEqual(encode_temperature(21.5), 215)
        self.assertEqual(decode_temperature(215), 21.5)

    def test_mock_timeout_and_reconnect(self):
        from examples.controls.local import MockLink
        link = MockLink([TimeoutError(), 21.5])
        self.assertIsNone(link.read())
        self.assertFalse(link.connected)
        self.assertEqual(link.read(), 21.5)
        self.assertTrue(link.connected)
        self.assertEqual(link.reconnects, 1)

    def test_exchange_conservation(self):
        q1, q2 = heat_exchange(310, 300, 5, 2)
        self.assertEqual((q1, q2), (-100, 100))

if __name__ == "__main__": unittest.main()
