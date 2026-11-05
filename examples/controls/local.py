"""Local-only safety and conservative thermal interface; no network I/O."""
import math

class Controller:
    def output(self, measured, setpoint, *, age, mode, manual=0.0):
        values = (measured, setpoint, age, manual)
        if not all(math.isfinite(v) for v in values) or age < 0 or age > 10 or not -50 <= measured <= 100 or not -50 <= setpoint <= 100:
            return 0.0
        if mode == "manual":
            return min(1.0, max(0.0, manual))
        if mode == "auto":
            return min(1.0, max(0.0, setpoint - measured))
        return 0.0

def heat_exchange(t_a, t_b, conductance, area):
    if not all(math.isfinite(v) for v in (t_a, t_b, conductance, area)) or conductance < 0 or area < 0:
        raise ValueError("finite temperatures and nonnegative conductance and area required")
    q = conductance * area * (t_a - t_b)
    return -q, q

# Classroom mapping only: signed 16-bit tenths of a degree Celsius.
def encode_temperature(celsius):
    if not math.isfinite(celsius) or not -50 <= celsius <= 100:
        raise ValueError("temperature out of range")
    return round(celsius * 10) & 0xffff

def decode_temperature(register):
    if not isinstance(register, int) or not 0 <= register <= 65535:
        raise ValueError("invalid register")
    return (register if register < 32768 else register - 65536) / 10

class MockLink:
    """Deterministic in-memory events, no timing or transport implementation."""
    def __init__(self, events):
        self.events = iter(events)
        self.connected = True
        self.reconnects = 0

    def read(self):
        if not self.connected:
            self.reconnects += 1
            self.connected = True
        event = next(self.events)
        if isinstance(event, TimeoutError):
            self.connected = False
            return None
        return event
