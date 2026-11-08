"""Offline teaching functions: no real BACnet, KNX, actuator or clock guarantee.

The priority-array mock lives in adapters.MockAnalogOutput (single copy)."""
import math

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
