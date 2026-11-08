"""Offline teaching functions: no real BACnet, KNX, actuator or clock guarantee."""
import math

class MockPriority:
    """Local priority array with relinquish; not a BACnet implementation."""
    def __init__(self): self.slots = {}
    def write(self, priority, value):
        if type(priority) is not int or not 1 <= priority <= 16:
            raise ValueError('priority must be 1..16')
        if value is None:
            self.slots.pop(priority, None)
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError('output must be finite in 0..1')
        else: self.slots[priority] = value
    def value(self): return self.slots[min(self.slots)] if self.slots else 0.0


def estimate_gain(t0, t1, dt, power):
    """Estimate K/(W s) neglecting losses, from two temperature samples."""
    if not all(math.isfinite(v) for v in (t0,t1,dt,power)) or dt <= 0 or power <= 0:
        raise ValueError('finite values, positive dt and power required')
    return (t1-t0)/(dt*power)


def wait_until(start, simulated_elapsed, monotonic, sleep):
    """Pace elapsed simulation seconds against a monotonic origin; return lag in s."""
    if not all(math.isfinite(v) for v in (start,simulated_elapsed)) or simulated_elapsed < 0:
        raise ValueError('invalid time')
    remaining = start + simulated_elapsed - monotonic()
    if remaining > 0: sleep(remaining)
    return max(0, -remaining)
