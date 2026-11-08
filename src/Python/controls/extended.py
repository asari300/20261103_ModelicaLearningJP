"""Offline educational controls. Never connect these safety examples to equipment."""
import math
import struct

class PID:
    """出力は 0〜out_max に収める（既定 1。hvac_capstone は kW のまま out_max=6 で使う）。"""
    def __init__(self, kp, ki, kd=0, out_max=1):
        if not (math.isfinite(out_max) and out_max > 0):
            raise ValueError('out_max must be finite and positive')
        self.kp, self.ki, self.kd, self.out_max = kp, ki, kd, out_max
        self.integral, self.previous = 0.0, None

    def step(self, setpoint, measured, dt, *, age=0, mode='auto', manual=0):
        if (not all(math.isfinite(x) for x in (setpoint, measured, dt, age, manual))
            or dt <= 0 or not 0 <= age <= 10 or not -50 <= measured <= 100
            or not -50 <= setpoint <= 100 or mode not in ('manual', 'auto')):
            self.previous = None
            return 0.0
        error = setpoint - measured
        if mode == 'manual':
            self.previous = None
            return max(0, min(self.out_max, manual))
        derivative = 0 if self.previous is None else (error - self.previous) / dt
        candidate = self.integral + error * dt
        raw = self.kp * error + self.ki * candidate + self.kd * derivative
        if 0 <= raw <= self.out_max or (raw > self.out_max and error < 0) or (raw < 0 and error > 0):
            self.integral = candidate
        self.previous = error
        return max(0, min(self.out_max, self.kp * error + self.ki * self.integral + self.kd * derivative))

class Thermostat:
    def __init__(self, low, high):
        if not low < high: raise ValueError('low must be below high')
        self.low, self.high, self.on = low, high, False
    def step(self, temperature):
        if not math.isfinite(temperature):
            self.on = False
        elif temperature <= self.low: self.on = True
        elif temperature >= self.high: self.on = False
        return int(self.on)

def mpc(temperature, target, gain, loss, dt):
    """One-step exhaustive finite-control-set MPC; not a constrained optimizer."""
    if not all(math.isfinite(x) for x in (temperature, target, gain, loss, dt)) or dt <= 0:
        raise ValueError('finite inputs and positive dt required')
    return min((0, 1), key=lambda u: (temperature + dt * (gain*u - loss) - target)**2)

def float_registers(value, word_swap=False):
    words = struct.unpack('>HH', struct.pack('>f', value))
    return words[::-1] if word_swap else words

def registers_float(words, word_swap=False):
    if len(words) != 2 or any(not isinstance(w, int) or not 0 <= w <= 65535 for w in words):
        raise ValueError('two uint16 registers required')
    return struct.unpack('>f', struct.pack('>HH', *(words[::-1] if word_swap else words)))[0]

def mock_point(protocol, point, value):
    if (protocol, point) not in {('bacnet', 'analogInput:1'), ('knx', '1/2/3')}:
        raise ValueError('unknown read-only mock point')
    if not math.isfinite(value) or not -50 <= value <= 100: raise ValueError('invalid temperature')
    return value

class RetryLink:
    """Simulated time and failures; no socket or device access."""
    def __init__(self, events):
        self.events, self.next_attempt, self.delay = iter(events), 0, 1
        self.value, self.timestamp = None, None
    def poll(self, now):
        if now < self.next_attempt: return None
        try:
            value = next(self.events)
            if isinstance(value, TimeoutError): raise value
            if not math.isfinite(value) or not -50 <= value <= 100: raise ValueError('invalid sample')
        except (TimeoutError, ValueError, StopIteration):
            self.value = None
            self.next_attempt = now + self.delay
            self.delay = min(8, self.delay * 2)
            return None
        self.value, self.timestamp, self.delay = value, now, 1
        return value
    def read(self, now, max_age):
        if self.timestamp is None or not 0 <= now - self.timestamp <= max_age: return None
        return self.value

class MockPlant:
    def __init__(self, temperature, capacity, loss):
        if capacity <= 0: raise ValueError('positive capacity required')
        self.temperature, self.capacity, self.loss = temperature, capacity, loss
    def read_temperature(self): return self.temperature
    def advance(self, output, dt): self.temperature += dt * (100*output - self.loss) / self.capacity

def control_step(plant, controller, target, dt, **safety):
    output = controller.step(target, plant.read_temperature(), dt, **safety)
    plant.advance(output, dt)
    return output
