#!/usr/bin/env python3
"""Modbus register encodings of the textbook, stdlib only (chapter 29; chapters 30 and 31 add figures in the same way).

Nothing here talks to a network.  What the chapter shows comes from code that already exists:

* src/Python/controls/modbus_loopback.py (read only): Handler is run on an in-memory request object and
  read_temperature on an in-memory connection, so the bytes and the decoded values are those of the
  real code without opening a socket.  The real TCP loopback is tests/test_modbus_loopback.py.
* src/Python/controls/extended.py (read only): float_registers and registers_float, the float32 <-> two
  registers pair (word order only).  The two byte-swapped orders are made by swapping the bytes of each word.
* src/Rust/esp32-modbus/src/lib.rs (read only): the RTU frames.  Rust is not built here.  crc16 below is an
  independent Python implementation of the procedure in the Modbus serial line specification, and build()
  checks that each frame it produces is written, byte for byte, as a test vector in lib.rs (cargo test runs in CI).
* encode_int16 is the only encoder written here: there is no Python encoder in the repository.  It follows
  encode_temperature in lib.rs (float32 arithmetic, rounding half away from zero).

* src/Python/controls/adapters.py (read only): MockAnalogOutput, the in-memory 16-slot priority mock of chapter 30.
  It is not BACnet on the wire: the repository never writes with a priority over UDP.

* src/Python/controls/adapters.py (read only): encode_dpt9 and decode_dpt9, the KNX DPT 9.001 two-byte float of chapter 31.
  The KNX tunnel loopback (protocol_loopback.py, needs XKNX) is not imported here.

Each figure has its own function (int16_figure, float32_figure, priority_figure, dpt9_figure), so that another chapter can add one.
"""
import csv
import math
import struct
import sys
from pathlib import Path
from unittest import mock

import svgplot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'controls'))
import modbus_loopback as mb  # noqa: E402
from extended import float_registers, registers_float  # noqa: E402
from adapters import MockAnalogOutput, decode_dpt9, encode_dpt9  # noqa: E402

TOPIC = 'register-encoding'
CHAPTERS = ('book/chapters/29-modbus.md', 'book/exercises/29-modbus.md',
            'book/chapters/30-bacnet.md', 'book/exercises/30-bacnet.md',
            'book/chapters/31-knx.md', 'book/exercises/31-knx.md')
RUST_LIB = Path(__file__).resolve().parents[2] / 'Rust/esp32-modbus/src/lib.rs'

TEMPS = (-40.0, -10.0, -1.0, -0.25, 0.0, 0.04, 21.5, 25.0, 100.0)   # degC, rows of the int16 table
FLOAT_VALUE = 21.5                                                  # degC, exact in float32 (0x41AC0000)
ORDERS = ('ABCD', 'CDAB', 'BADC', 'DCBA')   # byte names A (high) .. D (low) of the float32, in register order
CURVE = tuple(-30.0 + 0.5 * k for k in range(121))                  # -30 .. 30 degC, step 0.5
UNIT, TID = 1, 1                                                    # unit id and transaction id of the examples


# ---- the int16 x 0.1 degC encoding (holding register 0) --------------------------------------------------

def f32(x):
    """Round a Python float to float32 (what Rust's f32 arithmetic gives)."""
    return struct.unpack('>f', struct.pack('>f', x))[0]


def encode_int16(celsius):
    """Register word for a temperature, as encode_temperature in lib.rs.  None outside -3276.8 .. 3276.7 or NaN.

    shortcut: f32(a*b) is exact for these operands in float64, so one rounding to f32 matches Rust; the edge of
    the range is checked only through the test vectors of lib.rs, not exhaustively.
    """
    c = f32(celsius)
    if math.isnan(c) or not f32(-3276.8) <= c <= f32(3276.7):
        return None
    tenths = f32(c * 10.0)
    rounded = f32(tenths + 0.5) if tenths >= 0 else f32(tenths - 0.5)
    return max(-32768, min(32767, math.trunc(rounded))) & 0xFFFF


def signed(word):
    return word - 65536 if word >= 32768 else word


# ---- frames: the real handler and client on in-memory connections ----------------------------------------

class _Request:
    """What socketserver hands to Handler as self.request, over fixed bytes."""

    def __init__(self, data):
        self.data, self.sent = data, b''

    def settimeout(self, seconds):
        pass

    def recv(self, count):
        chunk, self.data = self.data[:count], self.data[count:]
        return chunk

    def sendall(self, data):
        self.sent += data


class _Server:
    def __init__(self, register):
        self.register = register


def tcp_reply(request, register):
    """The bytes the real Handler writes for these request bytes (b'' when it stays silent)."""
    connection = _Request(request)
    mb.Handler(connection, ('127.0.0.1', 0), _Server(register))
    return connection.sent


class _ClientConnection:
    """What read_temperature gets from socket.create_connection: the server side is Handler, in memory."""

    def __init__(self, register):
        self.register, self.sent, self.reply = register, b'', b''

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def sendall(self, data):
        self.sent = data
        self.reply = tcp_reply(data, self.register)

    def recv(self, count):
        chunk, self.reply = self.reply[:count], self.reply[count:]
        return chunk


def read_via_client(register):
    """(request bytes, decoded degC) of the real read_temperature against the real Handler holding `register`."""
    connection = _ClientConnection(register)
    with mock.patch.object(mb.socket, 'create_connection', lambda address, timeout=1: connection):
        value = mb.read_temperature(('127.0.0.1', 502))
    return connection.sent, value


def crc16(data):
    """CRC-16 of the Modbus serial line specification: preset 0xFFFF, shift right, XOR 0xA001 when the LSB was 1."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def rtu(frame_without_crc):
    """Append the CRC, low byte first."""
    return bytes(frame_without_crc) + crc16(frame_without_crc).to_bytes(2, 'little')


def rtu_response(word):
    """RTU answer of lib.rs `respond` to the FC03 read of register 0: unit, 03, 2, hi, lo, CRC."""
    return rtu(bytes((UNIT, 3, 2)) + word.to_bytes(2, 'big'))


def hexs(data, sep=' '):
    return sep.join(f'{b:02X}' for b in data)


def rust_literal(data):
    return '[' + ', '.join(f'0x{b:02X}' for b in data) + ']'


# ---- float32 in two registers ----------------------------------------------------------------------------

def swap_bytes(word):
    return ((word & 0xFF) << 8) | (word >> 8)


def float_words(value, order):
    """Two register words a device writes for a float32 `value` in the named byte order (A is the high byte)."""
    words = float_registers(value, word_swap=order in ('CDAB', 'DCBA'))
    return tuple(swap_bytes(w) for w in words) if order in ('BADC', 'DCBA') else tuple(words)


def read_float(words, order):
    """Decode two register words as the named order says (inverse of float_words)."""
    if order in ('BADC', 'DCBA'):
        words = tuple(swap_bytes(w) for w in words)
    return registers_float(words, word_swap=order in ('CDAB', 'DCBA'))


def number(x):
    return f'{x:.3g}'


# ---- BACnet priority array (chapter 30): the in-memory mock, nothing on the wire ------------------------------

PA_WRITES = ((8, 0.4), (4, 0.8), (12, 0.6), (4, 0.0), (4, None), (8, None), (12, None))   # (priority, value or NULL)
PLANT = {'tout': 5.0, 'target': 20.0, 'g': 100.0, 'qmax': 3000.0}   # the room of chapter 28 (degC, degC, W/K, W)
PID_CASES = (   # the PID output 0.5 holds 20 degC; the operator override is at priority 8
    ('A', ((12, 0.5),)),
    ('B', ((12, 0.5), (8, 0.2))),
    ('C', ((12, 0.5), (8, 0.2), (8, None))),
    ('D', ((4, 0.5), (8, 0.2))),
)
BAD_WRITES = (   # (label, priority, value, unit): the mock must refuse each with ValueError
    ('priority 0', 0, 0.5, '1'), ('priority 17', 17, 0.5, '1'), ('priority 4.0 (float)', 4.0, 0.5, '1'),
    ('priority True', True, 0.5, '1'), ('value 1.2', 4, 1.2, '1'), ('value -0.1', 4, -0.1, '1'),
    ('value NaN', 4, math.nan, '1'), ('unit K', 4, 0.5, 'K'),
)


def slots_text(slots):
    return ', '.join(f'{p}={slots[p]:.1f}' for p in sorted(slots)) or '-'


def priority_run(writes):
    """Replay (priority, value or None) writes on a new MockAnalogOutput.

    Rows: (step, action, slots text, active priority or '-', present value, slots dict)."""
    point = MockAnalogOutput('1')
    rows = [(0, 'start', '-', '-', point.value(), {})]
    for step, (priority, value) in enumerate(writes, 1):
        point.write(priority, value, '1')
        action = f'release {priority}' if value is None else f'write {priority} = {value:.1f}'
        active = min(point.slots) if point.slots else '-'
        rows.append((step, action, slots_text(point.slots), active, point.value(), dict(point.slots)))
    return rows


def steady_temperature(u):
    """Steady room temperature for a heater ratio u: G*(Tout - T) + Qmax*u = 0 (chapter 28)."""
    return PLANT['tout'] + PLANT['qmax'] * u / PLANT['g']


def rejected_writes():
    """(label, message) for each BAD_WRITES entry; message is '' if the mock wrongly accepted it."""
    rows = []
    for label, priority, value, unit in BAD_WRITES:
        try:
            MockAnalogOutput('1').write(priority, value, unit)
        except ValueError as exc:
            rows.append((label, str(exc)))
        else:
            rows.append((label, ''))
    return rows


def priority_figure(out, rows):
    """Present value and the three occupied slots against the write step (post steps)."""
    series = [{'name': 'present value', 'x': [r[0] for r in rows], 'y': [r[4] for r in rows], 'dash': ''}]
    for p, dash, color in zip((4, 8, 12), ('7 4', '2 3', '9 3 2 3'), ('#c1121f', '#2a9d8f', '#8a5a44')):
        held = [(r[0], r[5][p]) for r in rows if p in r[5]]
        series.append({'name': f'slot {p}', 'x': [x for x, _ in held], 'y': [y for _, y in held], 'dash': dash, 'color': color})
    svgplot.step_chart(
        Path(out) / 'priority_steps.svg', series,
        title='Present value and priority slots by write step',
        desc='Seven writes and releases on the priority mock. The present value follows the lowest occupied slot number: 0.4, 0.8, 0.8, 0.0, 0.4, 0.6, then 0.0 when all slots are empty. Slot 4 holds 0.8 then 0.0, slot 8 holds 0.4, slot 12 holds 0.6.',
        x_label='write step (-)', y_label='value (dimensionless)', y_min=-0.1, y_max=1.0)


# ---- KNX DPT 9.001 (chapter 31): the existing codec of adapters.py, nothing on the wire ------------------------

DPT9_TEMPS = (-5.0, -1.0, 20.0, 20.47, 20.474, 20.48, 20.49, 21.0, 21.5, 40.94, 40.95, 60.0)   # degC
DPT9_WINDOW = tuple(k / 1000 for k in range(20300, 20700))   # 20.300 .. 20.699 degC in 0.001 steps (400 points)


def dpt9_fields(word):
    """(exponent, signed mantissa) of a DPT 9 word: value = 0.01 * mantissa * 2**exponent."""
    return (word >> 11) & 15, (word & 0x7ff) - (2048 if word & 0x8000 else 0)


def dpt9_row(celsius):
    """(input, word text, wire bytes, exponent, mantissa, decoded, error) of encode_dpt9 followed by decode_dpt9."""
    data = encode_dpt9(celsius)
    exponent, mantissa = dpt9_fields(int.from_bytes(data, 'big'))
    decoded = decode_dpt9(data)
    return celsius, f'0x{data.hex().upper()}', hexs(data), exponent, mantissa, decoded, round(decoded - celsius, 6)


def dpt9_equal_codes(data):
    """Every (exponent, mantissa, word) that decodes to exactly the same value as `data` (0.01 steps)."""
    exponent, mantissa = dpt9_fields(int.from_bytes(data, 'big'))
    hundredths = mantissa << exponent
    codes = []
    for e in range(16):
        if hundredths % (1 << e) == 0 and -2048 <= hundredths >> e <= 2047:
            m = hundredths >> e
            codes.append((e, m, (0x8000 if m < 0 else 0) | (e << 11) | (m & 0x7ff)))
    return codes


def dpt9_exponents():
    """Per exponent: step (K), lowest and highest value (degC), largest rounding error (K), as text."""
    return [(e, f'{0.01 * 2 ** e:.2f}', f'{-2048 * 2 ** e / 100:.2f}', f'{2047 * 2 ** e / 100:.2f}', f'{0.005 * 2 ** e:.3f}')
            for e in range(16)]


def dpt9_figure(out, errors):
    """Rounding error (decoded - input) against temperature across the 20.48 degC change of exponent."""
    svgplot.line_chart(
        Path(out) / 'dpt9_error.svg',
        [{'name': 'decoded - input', 'x': [t for t, _ in errors], 'y': [e for _, e in errors]}],
        title='DPT 9.001 rounding error against temperature (20.3 to 20.7 degC)',
        desc='Error of decode_dpt9(encode_dpt9(T)) minus T for T from 20.300 to 20.699 degC in 0.001 steps. Up to 20.47 degC the exponent is 0 and the error stays within 0.005 K; from 20.48 degC the exponent is 1, the step doubles to 0.02 K and the error reaches 0.01 K. Dashed lines mark 0.005 K and 0.01 K.',
        x_label='temperature (degC)', y_label='error (K)', y_min=-0.012, y_max=0.012,
        hlines=((0.005, '+0.005 K', '2 3'), (-0.005, '-0.005 K', '2 3'), (0.01, '+0.01 K', '7 4'), (-0.01, '-0.01 K', '7 4')))


# ---- build -----------------------------------------------------------------------------------------------

def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def int16_rows():
    rows = []
    for celsius in TEMPS:
        word = encode_int16(celsius)
        _, decoded = read_via_client(word)
        rows.append((celsius, signed(word), word, f'0x{word:04X}', hexs(word.to_bytes(2, 'big')), decoded))
    return rows


def int16_figure(out):
    """Register value against temperature: the negative branch sits just below 65536 (the sign bit is 32768)."""
    pos = [t for t in CURVE if t >= 0]
    neg = [t for t in CURVE if t < 0]
    svgplot.line_chart(
        Path(out) / 'int16_wrap.svg',
        [{'name': 'T >= 0', 'x': pos, 'y': [encode_int16(t) for t in pos]},
         {'name': 'T < 0', 'x': neg, 'y': [encode_int16(t) for t in neg]}],
        title='Register word against temperature (int16, 0.1 degC)',
        desc='Unsigned value of the 16 bit register for -30 to 30 degC. Non-negative temperatures give 0 to 300; negative ones give 65236 to 65535, just below 65536. The dashed line marks 32768, the sign bit.',
        x_label='temperature (degC)', y_label='register word (uint16)',
        hlines=((32768, 'sign bit 32768', '7 4'),))


def float32_figure(out, matrix):
    """log10 of the magnitude a master decodes when the device wrote 21.5 as ABCD and the master assumes each order."""
    labels = list(ORDERS)
    values = [math.log10(abs(matrix['ABCD'][o])) for o in ORDERS]
    svgplot.bar_chart(
        Path(out) / 'float32_orders.svg', labels, values,
        title='Decoded magnitude by assumed byte order (device wrote ABCD)',
        desc='A device writes 21.5 degC as float32 in order ABCD. The bars show log10 of the absolute value a master gets when it assumes ABCD (correct, 1.33), CDAB, BADC or DCBA. The wrong orders give values near 1e-41 to 1e-12.',
        y_label='log10 |decoded value|', height=360)


def rust_vector_errors():
    """Every frame the chapter shows must be a test vector written in lib.rs (the Rust crate is not built here)."""
    text = RUST_LIB.read_text(encoding='utf-8')
    frames = (
        bytes.fromhex('010300000001840A'),
        rtu_response(encode_int16(21.5)),
        rtu_response(encode_int16(-10.0)),
        rtu(bytes.fromhex('018302')),
        rtu(bytes.fromhex('018601')),
        rtu(bytes.fromhex('010300010001')),
        rtu(bytes.fromhex('010600000001')),
    )
    missing = [rust_literal(f) for f in frames if rust_literal(f) not in text]
    for token in ('Some(215)', '0xFF9C', 'Some((-3i16) as u16)', 'Some(0)'):
        if token not in text:
            missing.append(token)
    return missing


def exercise_values():
    """Numbers of exercise 29 (strings, in the form the exercise writes them)."""
    word = encode_int16(-12.3)
    req2 = bytes.fromhex('000100000006010300000002')
    reply2 = tcp_reply(req2, 215)
    fc04 = bytes.fromhex('000100000006010400000001')
    words = float_words(23.4, 'ABCD')
    swapped = float_words(23.4, 'CDAB')
    rust_half = {t: encode_int16(t) for t in (0.25, 0.75)}
    return {
        'q1_raw': str(signed(word)), 'q1_word': str(word), 'q1_hex': f'0x{word:04X}', 'q1_unsigned': f'{word / 10:.1f}',
        'q5_crc': f'0x{crc16(bytes.fromhex("018401")):04X}',
        'q2_state': f'0x{crc16(bytes((1,))):04X}', 'q2_frame': hexs(rtu(bytes.fromhex('010300000002'))),
        'q2_crc': f'0x{crc16(bytes.fromhex("010300000002")):04X}',
        'q3_req': hexs(req2), 'q3_rsp': hexs(reply2),
        'q4_abcd': ' '.join(f'{w:04X}' for w in words), 'q4_cdab': ' '.join(f'{w:04X}' for w in swapped),
        'q4_wire': hexs(b''.join(w.to_bytes(2, 'big') for w in swapped)),
        'q4_read': number(read_float(swapped, 'ABCD')), 'q4_back': number(read_float(swapped, 'CDAB')),
        'q5_tcp': hexs(tcp_reply(fc04, 215)), 'q5_rtu': hexs(rtu(bytes.fromhex('018401'))),
        'q7': {t: (w, round(t * 10)) for t, w in rust_half.items()},
    }


def build(out):
    out = Path(out)
    # --- int16 x 0.1 table (the loopback decodes it through the real client)
    rows = int16_rows()
    word = {r[0]: r[2] for r in rows}
    assert word[21.5] == 215 and word[-10.0] == 0xFF9C and word[-0.25] == 0xFFFD and word[0.04] == 0, word
    assert encode_int16(float('nan')) is None and encode_int16(4000.0) is None
    assert round(-0.25 * 10) == -2          # Python rounds half to even; the Rust crate rounds away from zero
    write_csv(out / 'int16_encoding.csv',
              ('celsius', 'raw_signed', 'word_uint16', 'word_hex', 'register_bytes', 'decoded_celsius'), rows)

    # --- frames: real Handler/client in memory, RTU frames checked against lib.rs
    request, decoded = read_via_client(215)
    assert decoded == 21.5 and request == bytes.fromhex('000100000006010300000001')
    tcp_rsp = tcp_reply(request, 215)
    tcp_rsp_neg = tcp_reply(request, 0xFF9C)
    tcp_ex02 = tcp_reply(bytes.fromhex('000100000006010300010001'), 215)
    tcp_ex01 = tcp_reply(bytes.fromhex('000100000006010600000001'), 215)
    tcp_short = tcp_reply(bytes.fromhex('00010000000501030000'), 215)
    rtu_req = rtu(bytes.fromhex('010300000001'))
    rtu_rsp, rtu_rsp_neg = rtu_response(215), rtu_response(0xFF9C)
    rtu_ex02, rtu_ex01 = rtu(bytes.fromhex('018302')), rtu(bytes.fromhex('018601'))
    assert rtu_req == bytes.fromhex('010300000001840A') and crc16(rtu_req[:6]) == 0x0A84
    assert tcp_rsp[7:] == rtu_rsp[1:-2] and tcp_ex02[7:] == rtu_ex02[1:-2] and tcp_ex01[7:] == rtu_ex01[1:-2]
    assert tcp_short == b''                 # the handler stays silent on a wrong length field
    missing = rust_vector_errors()
    assert not missing, f'not test vectors in lib.rs: {missing}'
    frames = (
        ('tcp_request_fc03', request, 'Handler/read_temperature (in memory)'),
        ('tcp_response_21.5', tcp_rsp, 'Handler (in memory)'),
        ('tcp_response_-10.0', tcp_rsp_neg, 'Handler (in memory)'),
        ('tcp_exception_02_address', tcp_ex02, 'Handler (in memory)'),
        ('tcp_exception_01_write', tcp_ex01, 'Handler (in memory)'),
        ('rtu_request_fc03', rtu_req, 'lib.rs test vector'),
        ('rtu_response_21.5', rtu_rsp, 'lib.rs test vector'),
        ('rtu_response_-10.0', rtu_rsp_neg, 'lib.rs test vector'),
        ('rtu_exception_02_address', rtu_ex02, 'lib.rs test vector'),
        ('rtu_exception_01_write', rtu_ex01, 'lib.rs test vector'),
    )
    write_csv(out / 'frames.csv', ('name', 'hex', 'length', 'source'),
              [(n, hexs(b), len(b), s) for n, b, s in frames])

    # --- float32: four device orders x four assumed orders
    matrix = {}
    for device in ORDERS:
        words = float_words(FLOAT_VALUE, device)
        assert read_float(words, device) == FLOAT_VALUE
        matrix[device] = {assumed: read_float(words, assumed) for assumed in ORDERS}
    assert float_words(FLOAT_VALUE, 'ABCD') == (0x41AC, 0x0000) and float_registers(1.0) == (0x3F80, 0)
    write_csv(out / 'float32_orders.csv',
              ('device_order', 'register0', 'register1', 'wire_bytes') + tuple(f'read_as_{o}' for o in ORDERS),
              [(d, *(f'0x{w:04X}' for w in float_words(FLOAT_VALUE, d)),
                hexs(b''.join(w.to_bytes(2, 'big') for w in float_words(FLOAT_VALUE, d))),
                *(f'{matrix[d][a]:.6g}' for a in ORDERS)) for d in ORDERS])

    # --- misreadings of the int16 register and of the float32 pair
    w215, wneg = 215, word[-1.0]
    top_word = float_words(FLOAT_VALUE, 'ABCD')[0]
    misreads = (
        ('-1.0 degC read as unsigned', wneg, wneg / 10),
        ('21.5 degC with scale 1/100', w215, w215 / 100),
        ('float32 high word read as int16', top_word, signed(top_word) / 10),
    )
    write_csv(out / 'misreads.csv', ('case', 'word', 'decoded'), [(c, w, f'{v:.6g}') for c, w, v in misreads])

    int16_figure(out)
    float32_figure(out, matrix)
    ex = exercise_values()

    # --- chapter 30: the priority mock (in memory), a PID output written to it, and the refused writes
    pa = priority_run(PA_WRITES)
    assert [r[4] for r in pa] == [0.0, 0.4, 0.8, 0.8, 0.0, 0.4, 0.6, 0.0], pa      # the order the chapter walks through
    write_csv(out / 'priority_steps.csv', ('step', 'action', 'slots', 'active_priority', 'present_value'),
              [(r[0], r[1], r[2], r[3], f'{r[4]:.1f}') for r in pa])
    priority_figure(out, pa)
    u_needed = PLANT['g'] * (PLANT['target'] - PLANT['tout']) / PLANT['qmax']
    assert u_needed == 0.5 and steady_temperature(u_needed) == PLANT['target']
    pid_rows = []
    for name, writes in PID_CASES:
        last = priority_run(writes)[-1]
        action = ' / '.join(f'release {p}' if v is None else f'write {p} = {v:.1f}' for p, v in writes)
        pid_rows.append((name, action, last[2], last[3], f'{last[4]:.1f}', f'{steady_temperature(last[4]):.1f}'))
    write_csv(out / 'pid_override.csv', ('case', 'writes', 'slots', 'active_priority', 'present_value', 'steady_room_degC'), pid_rows)
    rejected = rejected_writes()
    assert all(msg for _, msg in rejected), rejected
    write_csv(out / 'rejected_writes.csv', ('input', 'mock_message'), rejected)
    ex30 = {}
    ex_rows = priority_run(((10, 0.3), (6, 0.7), (14, 0.9), (6, None), (10, None), (14, None)))
    ex30['q1'] = [f'{r[4]:.1f}' for r in ex_rows]
    ex30['q3_temp'] = f'{steady_temperature(0.3):.1f}'
    ex30['q3_gap'] = f'{PLANT["target"] - steady_temperature(0.3):.1f}'
    ex30['q4_temp'] = f'{steady_temperature(0.35):.1f}'
    ex30['q4_u'] = f'{PLANT["g"] * (17.0 - PLANT["tout"]) / PLANT["qmax"]:.1f}'
    ex30['pid_gap'] = f'{PLANT["target"] - steady_temperature(0.2):.1f}'      # deviation PID sees in case B

    # --- chapter 31: DPT 9.001 through the existing encode_dpt9 / decode_dpt9 (in memory)
    assert encode_dpt9(20) == bytes.fromhex('07d0') and encode_dpt9(21) == bytes.fromhex('0c1a')
    assert encode_dpt9(21.5) == bytes.fromhex('0c33') and decode_dpt9(bytes.fromhex('0c33')) == 21.5
    assert encode_dpt9(20.47) == bytes.fromhex('07ff') and encode_dpt9(20.48) == bytes.fromhex('0c00')
    dpt9 = [dpt9_row(t) for t in DPT9_TEMPS]
    write_csv(out / 'dpt9_codes.csv', ('input_celsius', 'word_hex', 'wire_bytes', 'exponent', 'mantissa', 'decoded_celsius', 'error_K'),
              [(t, w, b, e, m, f'{d:.2f}', f'{err:+.3f}') for t, w, b, e, m, d, err in dpt9])
    exponents = dpt9_exponents()
    assert exponents[0][1:] == ('0.01', '-20.48', '20.47', '0.005') and exponents[15][3] == '670760.96'
    write_csv(out / 'dpt9_exponents.csv', ('exponent', 'step_K', 'lowest_celsius', 'highest_celsius', 'max_error_K'), exponents)
    equal = dpt9_equal_codes(encode_dpt9(20.0))
    assert equal[:3] == [(0, 2000, 0x07D0), (1, 1000, 0x0BE8), (2, 500, 0x11F4)] and len(equal) == 5, equal
    errors = [(t, round(decode_dpt9(encode_dpt9(t)) - t, 6)) for t in DPT9_WINDOW]
    assert max(abs(e) for t, e in errors if t < 20.475) <= 0.005 + 1e-9
    assert max(abs(e) for t, e in errors if t >= 20.48) <= 0.01 + 1e-9 and abs(errors[-1][1]) <= 0.01
    dpt9_figure(out, errors)
    for bad in (float('nan'), True, 670760.96, -273.01, -671089.0):
        try:
            encode_dpt9(bad)
        except ValueError:
            continue
        raise AssertionError(f'encode_dpt9 accepted {bad!r}')
    top = bytes.fromhex('7fff')                                          # 7FFF is "invalid data" in the KNX rule: the codec neither makes nor reads it
    try:
        decode_dpt9(top)
    except ValueError:
        pass
    else:
        raise AssertionError('decode_dpt9 accepted 0x7FFF')
    assert encode_dpt9(670433.28) == bytes.fromhex('7ffe') and decode_dpt9(bytes.fromhex('7ffe')) == 670433.28
    by_t = {r[0]: r for r in dpt9}
    bits = struct.unpack('>I', struct.pack('>f', 21.5))[0]
    f32_step = struct.unpack('>f', struct.pack('>I', bits + 1))[0] - 21.5      # float32 spacing at 21.5 degC (2**-19)
    assert f32_step == 2 ** -19
    ex31 = {
        'q1_word': by_t[21.5][1], 'q1_hex': by_t[21.5][2], 'q3_word': dpt9_row(22.5)[1], 'q3_m': str(dpt9_row(22.5)[4]),
        'q4_word': by_t[-5.0][1], 'q5_word': by_t[60.0][1], 'q5_m': str(by_t[60.0][4]), 'q5_e': str(by_t[60.0][3]),
        'q5_step': f'{0.01 * 2 ** by_t[60.0][3]:.2f}', 'q5_err': f'{0.005 * 2 ** by_t[60.0][3]:.2f}',
        'f32_step': f'{f32_step:.1e}'.replace('e-0', 'e-'), 'neg_unsigned': f'{0.01 * (int(by_t[-5.0][1], 16) & 0x7ff):.2f}',
    }

    return {
        'ex': ex, 'rows': rows, 'matrix': matrix, 'misreads': misreads,
        'dpt9': dpt9, 'dpt9_exponents': exponents, 'dpt9_equal': equal, 'ex31': ex31, 'dpt9_top': top.hex().upper(),
        'tcp_req': hexs(request), 'tcp_rsp': hexs(tcp_rsp), 'tcp_rsp_neg': hexs(tcp_rsp_neg),
        'tcp_ex02': hexs(tcp_ex02), 'tcp_ex01': hexs(tcp_ex01),
        'rtu_req': hexs(rtu_req), 'rtu_rsp': hexs(rtu_rsp), 'rtu_rsp_neg': hexs(rtu_rsp_neg),
        'rtu_ex02': hexs(rtu_ex02), 'rtu_ex01': hexs(rtu_ex01),
        'crc_req': f'0x{crc16(rtu_req[:6]):04X}', 'crc_rsp': f'0x{crc16(rtu_rsp[:5]):04X}',
        'pdu_req': hexs(request[7:]), 'pdu_rsp': hexs(tcp_rsp[7:]), 'pdu_ex02': hexs(tcp_ex02[7:]), 'pdu_ex01': hexs(tcp_ex01[7:]),
        'tcp_len_rsp': len(tcp_rsp), 'rtu_len_rsp': len(rtu_rsp),
        'fl_hex': {d: ' '.join(f'{w:04X}' for w in float_words(FLOAT_VALUE, d)) for d in ORDERS},
        'fl_wire': {d: hexs(b''.join(w.to_bytes(2, 'big') for w in float_words(FLOAT_VALUE, d))) for d in ORDERS},
        'fl_abcd': {a: number(matrix['ABCD'][a]) for a in ORDERS},
        'fl_cdab': {a: number(matrix['CDAB'][a]) for a in ORDERS},
        'half_py': str(round(-0.25 * 10)),
        'w_neg1': str(wneg), 'unsigned_read': f'{wneg / 10:.1f}', 'scale100': f'{w215 / 100:.2f}',
        'top_word': str(top_word), 'top_read': f'{signed(top_word) / 10:.1f}',
        'k_resolution': '0.1', 'range_lo': '-3276.8', 'range_hi': '3276.7',
        'pa': pa, 'pid': pid_rows, 'rejected': rejected, 'ex30': ex30,
    }


def CLAIMS(values):
    v = values
    claims = [v[k] for k in (
        'tcp_req', 'tcp_rsp', 'tcp_rsp_neg', 'tcp_ex02', 'tcp_ex01', 'rtu_req', 'rtu_rsp', 'rtu_rsp_neg',
        'rtu_ex02', 'rtu_ex01', 'crc_req', 'crc_rsp', 'pdu_req', 'pdu_rsp', 'pdu_ex02', 'pdu_ex01',
        'w_neg1', 'unsigned_read', 'scale100', 'top_word', 'top_read')]
    claims += [str(v['tcp_len_rsp']), str(v['rtu_len_rsp'])]
    for celsius, raw, word, hex_word, pair, decoded in v['rows']:
        claims += [str(raw), str(word), hex_word, pair]
    claims += list(v['fl_wire'].values())
    claims += [f'{a}' for a in v['fl_abcd'].values() if a != '21.5'] + ['21.5']
    claims += [a for a in v['fl_cdab'].values() if a not in ('21.5',)]
    claims += list(v['fl_hex'].values())
    ex = v['ex']
    claims += [ex[k] for k in ('q1_raw', 'q1_word', 'q1_hex', 'q1_unsigned', 'q5_crc', 'q2_state', 'q2_frame', 'q2_crc', 'q3_req', 'q3_rsp',
                               'q4_abcd', 'q4_cdab', 'q4_wire', 'q4_read', 'q5_tcp', 'q5_rtu')]
    for rust_word, py_word in ex['q7'].values():
        claims += [str(rust_word), str(py_word)]
    for _, action, slots, active, present, _ in v['pa'][1:]:
        claims += [f'`{action}`', f'`{slots}`', f'{present:.1f}']
    for name, action, slots, active, present, temp in v['pid']:
        claims += [f'`{action}`', present, temp]
    claims += [label for label, _ in v['rejected']] + ['invalid priority or unit', 'invalid analog value']
    for t, word, wire, e, m, decoded, err in v['dpt9']:
        claims += [word, f'{decoded:.2f}']
    claims += [f'{err:+.3f}' for *_, err in v['dpt9'] if err]
    claims += [f'0x{w:04X}' for _, _, w in v['dpt9_equal'][:3]]
    claims += [r[1] for r in v['dpt9_exponents'][:5]] + [v['dpt9_exponents'][3][3], '670760.96', '0x' + v['dpt9_top']]
    e31 = v['ex31']
    claims += [e31[k] for k in ('q1_word', 'q3_word', 'q3_m', 'q4_word', 'q5_word', 'q5_m', 'q5_step', 'q5_err', 'f32_step', 'neg_unsigned')]
    e30 = v['ex30']
    claims += e30['q1'] + [e30['q3_temp'], e30['q3_gap'], e30['q4_temp'], e30['q4_u'], f"{e30['pid_gap']} K"]
    return claims


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
