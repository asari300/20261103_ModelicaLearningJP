"""Offline codecs and mapping contracts; no KNX/BACnet transport or hardware writes."""
import math


def _number(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def encode_dpt9(temperature_c):
    """Encode DPT 9.001, nearest representable value; reject overflow.

    Range -273 .. 670433.28 degC: 0x7FFF (670760.96) is reserved for invalid data in type 9.xxx, so 0x7FFE is the
    largest valid word (rule quoted through XKNX; the KNX spec text itself is not read).
    """
    if not _number(temperature_c) or not -273 <= temperature_c <= 670433.28:
        raise ValueError('temperature outside DPT9 range')
    for exponent in range(16):
        mantissa = round(temperature_c * 100 / (2 ** exponent))
        if -2048 <= mantissa <= 2047:
            word = (0x8000 if mantissa < 0 else 0) | (exponent << 11) | (mantissa & 0x7ff)
            return word.to_bytes(2, 'big')
    raise ValueError('temperature outside DPT9 range')


def decode_dpt9(data):
    if not isinstance(data, bytes) or len(data) != 2:
        raise ValueError('DPT9 requires two bytes')
    word = int.from_bytes(data, 'big')
    if word == 0x7fff:
        raise ValueError('DPT9 0x7FFF is invalid data')
    mantissa = (word & 0x7ff) - (2048 if word & 0x8000 else 0)
    return 0.01 * mantissa * (2 ** ((word >> 11) & 15))


def map_fc03_temperature(read_celsius, set_variable, variable, unit):
    """Bridge a loopback FC03 temperature reader to an injected FMU setter."""
    if not isinstance(variable, str) or not variable or unit not in ('K', 'degC'):
        raise ValueError('explicit variable and temperature unit required')
    value = read_celsius()
    if not _number(value) or value < -273.15:
        raise ValueError('invalid temperature')
    set_variable(variable, value + 273.15 if unit == 'K' else value)


class MockAnalogOutput:
    """Dimensionless 0..1 priority mock, not BACnet wire semantics."""
    def __init__(self, unit, relinquish_default=0.0):
        if unit != '1': raise ValueError('only dimensionless unit 1')
        if not _number(relinquish_default) or not 0 <= relinquish_default <= 1:
            raise ValueError('invalid relinquish default')
        self.unit = unit
        self.relinquish_default = relinquish_default
        self.slots = {}

    def write(self, priority, value, unit):
        if type(priority) is not int or not 1 <= priority <= 16 or unit != self.unit:
            raise ValueError('invalid priority or unit')
        if value is None:
            self.slots.pop(priority, None)
        elif not _number(value) or not 0 <= value <= 1:
            raise ValueError('invalid analog value')
        else:
            self.slots[priority] = value

    def value(self):
        return self.slots[min(self.slots)] if self.slots else self.relinquish_default
