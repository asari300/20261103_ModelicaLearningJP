"""25〜36 章の演習（book/exercises/25-*.md〜36-*.md、S188 の監査）の解答の数字の検査。標準ライブラリだけ、通信しない（omc・Rumoca・OpenFOAM・preCICE・FMPy は呼ばない）。

演習の解答の数字は、(a) data/ の CSV（記録と、図のモジュールが書いた値）、(b) src/ の既存の関数（extended.PID・MockAnalogOutput・encode_dpt9・solid-slab の 1 次元モデル）、
(c) 手計算の式、のどれか。ここで同じ計算をやり直し、解答に書いた数字と有効数字の桁まで合わせる（CHECKS）。逆向きも見る（計算した値が解答に書かれていること）。
問題の文・冒頭の文に書いて与えた数字は、解答で繰り返してよい。16 進のバイト列・ハッシュは HEX、run の番号などの記録の転記は RECORDS（記録のファイルに載っていること）で見る。
数字にならない主張は FACTS で見る。`python3 tests/test_chapter_exercises_c.py --dump` は、問いごとの「計算した値」と「照合されなかった解答の数字」を表示する。
"""
import csv
import functools
import hashlib
import importlib.util
import math
import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ex_c_load import FILES, ROOT, load, matches, new_tokens, significant, tokens  # noqa: E402

for sub in ('src/Python/controls', 'src/Python/figures'):
    sys.path.insert(0, str(ROOT / sub))
import adapters  # noqa: E402
import extended  # noqa: E402

CHECKS, FACTS = {}, {}
HEX, RECORDS, ALLOW = {}, {}, {}
exp = math.exp


def check(n, pid):
    def reg(fn):
        CHECKS[(n, pid)] = fn
        return fn
    return reg


def fact(n, pid):
    def reg(fn):
        FACTS[(n, pid)] = fn
        return fn
    return reg


def rows(rel):
    with (ROOT / 'data' / rel).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def cell(rel, column, **where):
    hit = [r for r in rows(rel) if all(r[k] == str(v) for k, v in where.items())]
    assert len(hit) == 1, (rel, where, len(hit))
    return float(hit[0][column])


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def line_of(rel, needle, *more):
    """ファイルの中で needle（と more）をすべて含む最初の行の番号（1 始まり）。"""
    for i, text in enumerate(read(rel).splitlines(), 1):
        if needle in text and all(m in text for m in more):
            return i
    raise KeyError((rel, needle))


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- 25 協調シミュレーション -------------------------------------------------------------------------------------------

C1, C2, G25 = 1e6, 4e6, 100.0
LAM = G25 * (1 / C1 + 1 / C2)


@check(25, '1')
def _():
    a1, a2, h = G25 * 1000 / C1, G25 * 1000 / C2, 1000
    return [a1, a2, -a1, -a2, exp(-a1) + exp(-a2) - 1, -(a1 + a2), exp(-a1 - a2), exp(-LAM * h)]


@check(25, '2')
def _():
    j = lambda h: cell('cosim-step/cosim_error.csv', 'jacobi_max_K', H_s=h)
    return [j(2000), j(1000), j(1000) / j(2000), j(500), 250, j(250), j(250) / j(500)]


@check(25, '3')
def _():
    return [1 / C1, 1 / C2, LAM, 2 / LAM, LAM * 20000, 1 - LAM * 20000, 1.5, 1.5 ** 10]


@check(25, '4')
def _():
    return [cell('cosim-step/cosim_error.csv', 'gs_ab_final_T1_K', H_s=1000), cell('cosim-step/cosim_error.csv', 'gs_ba_final_T1_K', H_s=1000)]


@check(25, '5')
def _():
    t1, t2, rs, g = 17.0, 5.0, 0.01, G25
    q = [0.0]
    for _ in range(4):
        q.append(g * (t1 - (t2 + rs * q[-1])))
    assert q == [0.0, 1200.0, 0.0, 1200.0, 0.0]          # 往復して収束しない
    return [1 / (1 / g + 0.005), t1 - t2, g * (t1 - t2) / (1 + g * 0.005), q[1], g * (t1 - t2) / (1 + g * rs), 1 / (1 + g * rs)]


RECORDS[(25, '6')] = {'42457940336': ['book/chapters/25-cosimulation.md']}


# --- 26 OpenFOAM と熱境界 ------------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=None)
def slab_errors(n, dts):
    check_py = module('src/OpenFOAM/solid-slab/check.py', 'solid_slab_check_c')
    out = []
    for dt in dts:
        out.append(max(abs(v - check_py.exact((i + 0.5) / n, 100.0)) for i, v in enumerate(check_py.fv_1d(100.0, dt, n))))
    return out


@check(26, '1')
def _():
    q, a = (10, 20), (2, 3)
    big = sum(x * y for x, y in zip(q, a))
    return [big, -big, -big * 5, 300 + (-big * 5) / 100]


@check(26, '2')
def _():
    e = [cell('recorded-convergence/convergence_space.csv', 'ci_error_K', n_cells=n) for n in (20, 40, 80)]
    t = [cell('recorded-convergence/convergence_time.csv', 'ci_difference_K', dt_s=d) for d in (1, 0.5, 0.25)]
    r, s = [e[0] / e[1], e[1] / e[2]], [t[0] / t[1], t[1] / t[2]]
    return r + [math.log2(x) for x in r] + s + [math.log2(s[0]), 3.7, 4.3, 1.9, 2.1]


@check(26, '3')
def _():
    errors = slab_errors(40, (1.0, 0.5, 0.25, 0.125, 0.0125))
    return [0.5, 0.25] + errors                       # 刻みが小さくなるほど 0.0248 K に上から近づく（FACT 26-3 が単調に減ることを見る）


@fact(26, '3')
def _():
    errors = slab_errors(40, (1.0, 0.5, 0.25, 0.125, 0.0125))
    ci = cell('recorded-convergence/convergence_space.csv', 'ci_error_K', n_cells=40)
    return all(a > b for a, b in zip(errors, errors[1:])) and abs(errors[-1] - ci) < 1e-6        # 解析解との差は同じ向きで、CI の 0.024771 K に上から近づく


RECORDS[(26, '2')] ={tok: ['src/OpenFOAM/solid-slab/convergence.py'] for tok in ('3.7', '4.3', '1.9', '2.1')}
RECORDS[(26, '4')] = {'42463390822': ['book/chapters/26-openfoam.md']}


@check(26, '5')
def _():
    sp, tm = rows('recorded-convergence/convergence_space.csv'), rows('recorded-convergence/convergence_time.csv')
    top = max(sp, key=lambda r: float(r['abs_difference_K']))
    worst = max(tm, key=lambda r: float(r['abs_difference_K']))
    return [float(top['n_cells']), float(top['abs_difference_K']), float(worst['abs_difference_K']), 1e-6]


@check(26, 'D')
def _():
    c, t0, t1, hot = 1e5, 300.0, 302.793333, 1.35799e7
    return [c * (t1 - t0), c * (t1 - t0) / hot * 100, 9.7e-6 * hot]


# --- 27 Rumoca ---------------------------------------------------------------------------------------------------------

@check(27, '1')
def _():
    return [exp(-1)]


@check(27, '2')
def _():
    ci = cell('recorded-convergence/rumoca_decay.csv', 'rumoca_ci_x', t_s=10)
    e8 = 0.36787963 - 0.36787944
    return [ci - exp(-1), ci, exp(-1), e8, (ci - exp(-1)) / exp(-1), cell('recorded-convergence/rumoca_decay.csv', 'rumoca_error', t_s=0.1)]


@check(27, '3')
def _():
    x = 0.99 ** 100
    return [0.99, x, exp(-1) - x, (exp(-1) - x) / 1.94e-7, 1e-6]


RECORDS[(27, '3')] = {'1e-6': ['book/chapters/27-rumoca.md']}


@check(27, '5')
def _():
    return [module('src/Modelica/rumoca/verify_decay.py', 'verify_decay_c').TOL]


# --- 28 PID・オンオフ・1 ステップ MPC ----------------------------------------------------------------------------------

@check(28, '1')
def _():
    return [0.5 * 3000 / 100, cell('controls-step/p_offset.csv', 'offset_formula_k', kp_per_k=0.5), cell('controls-step/p_offset.csv', 'u_final', kp_per_k=0.5),
            20 - 15 / 16]


@check(28, '2')
def _():
    pid = extended.PID(0.2, 2e-4, 0)
    u0 = pid.step(20, 17, 10)
    return [3 * 10, u0, 17 + 10 * (100 * (5 - 17) + 3000 * u0) / 1e6]


@check(28, '3')
def _():
    return [cell('controls-step/thermostat_dt.csv', 'switches_24h', sampling_s=s) for s in (1, 10, 60)] + [cell('controls-step/thermostat_band.csv', 'switches_24h', half_width_k=k) for k in ('0.25', '0.50')]


@check(28, '4')
def _():
    return [(20 - 5) / (1 + 0.2 * 3000 / 100), cell('controls-step/comparison.csv', 'iae_kh', controller='MPC')]


@check(28, '5')
def _():
    w = rows('controls-step/windup.csv')
    return [max(float(r['t_gated_c']) for r in w) - 20, max(float(r['t_plain_c']) for r in w) - 20]


@check(28, 'D')
def _():
    half = [10 * 3000 / (2 * 1e6), 60 * 3000 / (2 * 1e6)]
    return half + [cell('controls-step/mpc_dt.csv', 'switches_24h', step_s=s) for s in (10, 60)]


# --- 29 Modbus ---------------------------------------------------------------------------------------------------------

def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def with_crc(body):
    return bytes(body) + crc16(body).to_bytes(2, 'little')


def hexs(data):
    return ' '.join(f'{b:02X}' for b in data)


def mbap(pdu, tid=1, unit=1):
    return tid.to_bytes(2, 'big') + b'\x00\x00' + (len(pdu) + 1).to_bytes(2, 'big') + bytes([unit]) + pdu


def f32_words(x):
    import struct
    return struct.unpack('>HH', struct.pack('>f', x))


@check(29, '1')
def _():
    raw = round(10 * -12.3)
    return [raw, 65536, -raw, 65536 + raw, (65536 + raw) / 10]


HEX[(29, '2')] = lambda: ['0xFFFE', '0x807E', '0x0BC4', hexs(with_crc(bytes([1, 3, 0, 0, 0, 2])))[-5:]]
HEX[(29, '3')] = lambda: [hexs(mbap(bytes([3, 0, 0, 0, 2]))), hexs(mbap(bytes([0x83, 2])))]
HEX[(29, '4')] = lambda: ['41BB', '3333', hexs(b'\x33\x33\x41\xbb')]
HEX[(29, '5')] = lambda: [hexs(mbap(bytes([0x84, 1]))), hexs(with_crc(bytes([1, 0x84, 1]))), f'0x{crc16(bytes([1, 0x84, 1])):04X}']


@check(29, '4')
def _():
    import struct
    hi, lo = f32_words(23.4)
    wire = struct.pack('>HH', lo, hi)
    return [struct.unpack('>f', wire)[0]]


@check(29, '6')
def _():
    return [32768, 65526, 65536, 65526 - 65536, (65526 - 65536) / 10]


ALLOW[(29, '6')] = {'21.5': '例示の温度（問題 6 の (c) の「想定の値」。式の値ではない）'}


@check(29, 'D')
def _():
    return [10 * 0.25, 10 * 0.75, 0.1, -32768 / 10, 32767 / 10]


@fact(29, 'D')
def _():
    rust = lambda x: math.floor(x + 0.5) if x >= 0 else -math.floor(-x + 0.5)
    return (rust(2.5), round(2.5), rust(7.5), round(7.5), rust(-2.5), round(-2.5)) == (3, 2, 8, 8, -3, -2)


@fact(29, '3')
def _():
    """教材の TCP サーバ（src/Python/controls/modbus_loopback.py）は、個数 2 の FC03 に例外 02 で答える。"""
    import socketserver  # noqa: F401
    mb = module('src/Python/controls/modbus_loopback.py', 'modbus_loopback_c')

    class Conn:
        def __init__(self, data):
            self.data, self.sent = data, b''

        def settimeout(self, s):
            pass

        def recv(self, n):
            chunk, self.data = self.data[:n], self.data[n:]
            return chunk

        def sendall(self, d):
            self.sent += d

    class Srv:
        register = 215

    def ask(pdu):
        c = Conn(mbap(pdu))
        mb.Handler(c, ('127.0.0.1', 0), Srv())
        return c.sent
    return ask(bytes([3, 0, 0, 0, 2])) == mbap(bytes([0x83, 2])) and ask(bytes([4, 0, 0, 0, 1])) == mbap(bytes([0x84, 1])) and ask(bytes([3, 0, 0, 0, 1]))[-2:] == b'\x00\xd7'


# --- 30 BACnet -------------------------------------------------------------------------------------------------------

def point(*writes):
    p = adapters.MockAnalogOutput('1')
    out = []
    for prio, v in writes:
        p.write(prio, v, '1')
        out.append(p.value())
    return out


@fact(30, '1')
def _():
    return point((10, 0.3), (6, 0.7), (14, 0.9), (6, None), (10, None), (14, None)) == [0.3, 0.7, 0.7, 0.3, 0.9, 0.0]


@check(30, '2')
def _():
    return [cell('register-encoding/priority_steps.csv', 'present_value', step=5)]


@check(30, '3')
def _():
    u = point((12, 0.5), (8, 0.3))[-1]
    t = 5 + 3000 * u / 100
    return [t, 20 - t]


@check(30, '4')
def _():
    return [5 + 3000 * 0.35 / 100, 100 * (17.0 - 5) / 3000]


RECORDS[(30, '5')] = {'127.0': ['book/chapters/30-bacnet.md']}


@check(30, '6')
def _():
    slots = next(r['slots'] for r in rows('register-encoding/pid_override.csv') if r['case'] == 'B')   # "8=0.2, 12=0.5"
    return [float(max(int(s.split('=')[0]) for s in slots.split(', ')))]


@fact(30, 'D')
def _():
    p = adapters.MockAnalogOutput('1')
    msgs = set()
    for prio, v, unit in ((17, 0.5, '1'), (4.0, 0.5, '1'), (True, 0.5, '1'), (4, 1.2, '1'), (4, math.nan, '1'), (4, 0.5, 'K')):
        try:
            p.write(prio, v, unit)
        except ValueError as exc:
            msgs.add(str(exc))
        else:
            return False
    return msgs == {'invalid priority or unit', 'invalid analog value'}


# --- 31 KNX DPT 9.001 ---------------------------------------------------------------------------------------------------

def dpt9(t):
    for e in range(16):
        m = round(t * 100 / 2 ** e)
        if -2048 <= m <= 2047:
            return e, m, (0x8000 if m < 0 else 0) | (e << 11) | (m & 0x7FF)
    raise ValueError(t)


@fact(31, '0')
def _():
    return all(int.from_bytes(adapters.encode_dpt9(t), 'big') == dpt9(t)[2] for t in (21.5, 22.5, -5.0, 60.0, 20.0, 20.47, 20.48))


@check(31, '1')
def _():
    return [-273, 100, 100 * 21.5, dpt9(21.5)[1]]


HEX[(31, '1')] = lambda: [f'0x{dpt9(21.5)[2]:04X}', hexs(dpt9(21.5)[2].to_bytes(2, 'big'))]


@check(31, '2')
def _():
    return [0.01 * 2, 0.005, 0.010]


@check(31, '3')
def _():
    e, m, w = dpt9(22.5)
    return [100 * 22.5, m, 0.01 * m * 2 ** e]


HEX[(31, '3')] = lambda: [f'0x{dpt9(22.5)[2]:04X}']


@check(31, '4')
def _():
    e, m, w = dpt9(-5.0)
    return [m, 2048, -m, 2048 + m, 0.01 * (2048 + m)]


HEX[(31, '4')] = lambda: [f'0x{dpt9(-5.0)[2]:04X}', f'0x{2048 + dpt9(-5.0)[1]:03X}'.replace('0x0', '0x')]


@check(31, '5')
def _():
    e, m, w = dpt9(60.0)
    return [100 * 60, 100 * 60 / 2, 100 * 60 / 4, m, 0.01 * 2 ** e, 0.005 * 2 ** e, 0.01 * 2 ** 3, 2047 * 8 / 100, 0.01 * 2 ** 4]


HEX[(31, '5')] = lambda: [f'0x{dpt9(60.0)[2]:04X}']
RECORDS[(31, '6')] = {'127.0': ['book/chapters/31-knx.md']}


@check(31, '7')
def _():
    return [1000, 20.00, 20.48, 0.02]


HEX[(31, '7')] = lambda: ['0x07D0', '0x0BE8', '0x7FFF']


@fact(31, '7')
def _():
    ok = adapters.decode_dpt9((0x07D0).to_bytes(2, 'big')) == 20.0 == adapters.decode_dpt9((0x0BE8).to_bytes(2, 'big'))
    try:
        adapters.decode_dpt9(b'\x7f\xff')
    except ValueError:
        return ok
    return False


@check(31, 'D')
def _():
    return [0.05, 10, 11]


@fact(31, 'D')
def _():
    f = lambda age: extended.PID(0.2, 0.0005, 0).step(22.0, 18.0, 10, age=age)
    src = read('src/Python/controls/protocol_loopback.py')
    return f(10) > 0 and f(11) == 0.0 and 'sock_recvfrom(client, 2048), .05)' in src


# --- 32 FMU・制御・通信の分離 ------------------------------------------------------------------------------------------

@check(32, '1')
def _():
    return [293.15 - 273.15, 295.15 - 273.15, 295.15 - 293.15, 273.15]


RECORDS[(32, '1')] = {'273.15': ['book/chapters/32-integration.md']}


@check(32, '2')
def _():
    r = rows('thermal-native/thermal_closed_loop.csv')
    t0, t1 = float(r[0]['temperature_K']), float(r[1]['temperature_K'])
    e0, e1 = 295.15 - t0, 295.15 - t1
    i1 = e0 * 10 + e1 * 10
    u1 = 0.2 * e1 + 0.0005 * i1
    return [e0, 0.2 * e0, e0 * 10, 0.0005 * e0 * 10, 0.2 * e0 + 0.0005 * e0 * 10, 100 * (0.2 * e0 + 0.0005 * e0 * 10), e1, 0.2 * e1, i1, 0.0005 * i1, u1, 100 * u1, float(r[1]['power_W'])]


@check(32, '3')
def _():
    r = rows('thermal-native/thermal_closed_loop.csv')
    last = float(r[-1]['time_s'])
    return [len(r), last + 10, last]


@check(32, '4')
def _():
    stall = [cell('integration-clock/clock_lag.csv', 'stall_lag_s', sim_time_s=t) for t in (210, 220, 230)]
    slow = rows('integration-clock/clock_lag.csv')
    first = next(r for r in slow if float(r['slow_lag_s']) > 10)
    pid = extended.PID(0.2, 0.0005, 0)
    p10 = pid.step(22.0, 18.0, 10, age=10) * 100
    pid2 = extended.PID(0.2, 0.0005, 0)
    p11 = pid2.step(22.0, 18.0, 10, age=11) * 100
    return stall + [25 - 10, 10 + 10, 20 - 10, float(first['sim_time_s']), float(first['slow_lag_s']), cell('integration-clock/clock_lag.csv', 'slow_lag_s', sim_time_s=600), p11, p10]


RECORDS[(32, '5')] = {'42460560782': ['book/chapters/32-integration.md'], '0.0127': ['book/chapters/32-integration.md']}


@fact(32, '6')
def _():
    return extended.PID(0.2, 0.0005, 0).step(295.15, 291.15, 10) == 0.0


# --- 33 検証・推定・感度・不確かさ -----------------------------------------------------------------------------------

def ident_data():
    rng = random.Random(33)
    ts = [600.0 * k for k in range(37)]
    y = [5 + 15 * (1 - exp(-t / 10000)) + (2 * rng.random() - 1) * 0.2 for t in ts]
    return ts, y


def residual(ts, y, g=100.0, c=1e6, q=1500.0):
    trap = sum((ts[i + 1] - ts[i]) * ((y[i] - 5) + (y[i + 1] - 5)) / 2 for i in range(len(ts) - 1))
    return c * (y[-1] - y[0]) + g * trap - q * (ts[-1] - ts[0])


@check(33, '1')
def _():
    dt_rel, p_rel = 0.2 / 2, 0.02
    lo, hi = 1.8 / (2 * 1.02), 2.2 / (2 * 0.98)
    s_t, s_p = dt_rel / math.sqrt(3), p_rel / math.sqrt(3)
    return [dt_rel * 100, (dt_rel + p_rel) * 100, 1 - dt_rel - p_rel, 1 + dt_rel + p_rel, lo, hi, 1 - dt_rel, 1 + dt_rel, s_t * 100, s_p * 100, math.hypot(s_t, s_p) * 100, math.hypot(s_t, s_p)]


@check(33, '2')
def _():
    g = 1500 / (19.90 - 5)
    return [g, 9861 * g]


@check(33, '3')
def _():
    x = 1.0
    sg, sc = -15 * (1 - exp(-x) - x * exp(-x)), -15 * x * exp(-x)
    t = lambda g: 5 + 1500 / g * (1 - exp(-10000 * g / 1e6))
    return [sg, sc, sg + sc, t(100) , -(t(100) - 5), -sg * 0.1, t(100) - t(110)]


def g_shifts():
    """(G を 1 % ずらした残差、10 % ずらした残差、G = 0 の残差、真の G の残差、1 % の動き、10 % の動き、雑音の標準偏差)、kJ。種 33 のデータ。"""
    ts, y = ident_data()
    r = lambda g: residual(ts, y, g=g) / 1000
    noise = cell('identification/balance.csv', 'residual_j', case='noise std of the residual (Monte Carlo)') / 1000     # 1000 回の標準偏差の記録
    return r(101.0), r(110.0), r(0.0), r(100.0), r(101.0) - r(100.0), r(110.0) - r(100.0), noise


@check(33, '4')
def _():
    r1, r10, r0, rt, s1, s10, noise = g_shifts()
    gen = 1500 * 21600 / 1e6
    stored = 15 * (1 - exp(-2.16))
    boundary = 100 * (15 * 21600 - 15 * 10000 * (1 - exp(-2.16))) / 1e6
    return [gen, stored, boundary, boundary / gen * 100, r0, r1, rt, s1, s1 / noise, 10, r10, s10, s10 / noise]


@fact(33, '4')
def _():
    """G の 1 % のずれによる残差の動き（192 kJ）は、同じ種のデータで真の G の残差からの差。厳密な応答でも同じ大きさ（191 kJ）で、雑音の標準偏差の 1.1 倍。"""
    r1, r10, r0, rt, s1, s10, noise = g_shifts()
    ts = [600.0 * k for k in range(37)]
    ye = [5 + 15 * (1 - exp(-t / 10000)) for t in ts]
    exact_shift = (residual(ts, ye, g=101.0) - residual(ts, ye)) / 1000
    return abs(s1 - exact_shift) < 1.0 and 1.0 < s1 / noise < 1.2 and abs(r1 - (rt + s1)) < 1e-9


RECORDS[(33, '5')] = {'1000': ['book/chapters/33-validation.md']}


@check(33, '5')
def _():
    f = lambda w, c: cell('identification/gain_window.csv', c, window_s=w)
    r1, r10, r0, rt, s1, s10, noise = g_shifts()
    return [cell('identification/fit_monte_carlo.csv', 'mc_std', **{'parameter': 'G [W/K]'}), s1, noise, f(3600, 'noise_std_pct'), f(3600, 'bias_pct'), f(3600, 'rmse_pct'), f(1500, 'rmse_pct')]


@check(33, 'D')
def _():
    return [min(float(r['rmse_pct']) for r in rows('identification/gain_window.csv')), cell('identification/fit_monte_carlo.csv', 'mc_std', **{'parameter': 'C [J/K]'}) / 1e6 * 100]


# --- 34 国内外の知財と公開事例 ---------------------------------------------------------------------------------------

@check(34, '1')
def _():
    return [len(rows('ip-inventory/inventory.csv'))]


RECORDS[(34, '4')] = {'3.0': ['data/ip-inventory/inventory.csv']}


@fact(34, '2')
def _():
    lic = rows('ip-inventory/catalog_license.csv')
    n = {k: sum(1 for r in lic if r['license_column'] == k) for k in ('null', 'noted', 'plain')}
    return len(lic) == 15 and (n['null'], n['noted'], n['plain']) == (6, 7, 2)


@fact(34, '3')
def _():
    lic = read('LICENSE').splitlines()
    return any(re.match(r'\s+2\. Grant of Copyright License', x) for x in lic) and any(re.match(r'\s+3\. Grant of Patent License', x) for x in lic) \
        and any(re.match(r'\s+6\. Trademarks', x) for x in lic)


@fact(34, '5')
def _():
    inv = rows('ip-inventory/inventory.csv')
    n = {k: sum(1 for r in inv if r['class'] == k) for k in ('bundled', 'fetched only', 'not bundled')}
    return (n['bundled'], n['fetched only'], n['not bundled']) == (5, 4, 1)


# --- 35 FMU の流通と再現可能性 ------------------------------------------------------------------------------------------

def sha(b):
    return hashlib.sha256(b).hexdigest()


def flips(base):
    d0 = int(sha(base), 16)
    out = []
    for i in range(len(base) * 8):
        b = bytearray(base)
        b[i // 8] ^= 1 << (7 - i % 8)
        out.append(bin(d0 ^ int(sha(bytes(b)), 16)).count('1'))
    return out


@check(35, '1')
def _():
    base = b'Feedthrough.fmu'
    f = flips(base)
    return [bin(int(sha(base), 16) ^ int(sha(b'Feedthrough.fmt'), 16)).count('1'), min(f), max(f), sum(f) / len(f)]


HEX[(35, '1')] = lambda: [sha(b'Feedthrough.fmu')[:8]]
RECORDS[(35, '2')] = {'2.0': ['scripts/fetch_reference_fmu.py']}


@check(35, '2')
def _():
    return [line_of('scripts/fetch_reference_fmu.py', 'FMU_HASH ='), line_of('scripts/fetch_reference_fmu.py', 'raise ValueError')]


@check(35, '3')
def _():
    c = rows('sha256-example/container.csv')
    return [float(c[0]['zip_bytes']), line_of('src/Python/ssp/build_ssp.py', 'ZipInfo(', '(1980, 1, 1, 0, 0, 0)'), 1980]


HEX[(35, '3')] = lambda: [rows('sha256-example/container.csv')[0]['member_sha256'][:8], rows('sha256-example/container.csv')[0]['zip_sha256'][:8], rows('sha256-example/container.csv')[1]['zip_sha256'][:8]]


@fact(35, '3')
def _():
    c = rows('sha256-example/container.csv')
    return c[0]['member_sha256'] == c[1]['member_sha256'] and c[0]['zip_sha256'] != c[1]['zip_sha256'] and c[0]['zip_bytes'] == c[1]['zip_bytes'] == '178' and c[2]['modified_time'] == '10 102'


RECORDS[(35, '5')] = {'46887221268': ['book/chapters/35-fmu-distribution.md'], '2026': ['book/chapters/35-fmu-distribution.md'], '12': ['book/chapters/35-fmu-distribution.md']}


# --- 36 総合 -----------------------------------------------------------------------------------------------------------

def hv(name, col):
    return cell('hvac/hvac_summary.csv', col, controller=name)


def r2(name, col):
    return cell('capstone-sweep/r_sweep.csv', col, resistance_k_per_kw='2.0', controller=name)


def s2_exact(name):
    return sum((21 - float(r['temperature_c'])) ** 2 * 0.25 for r in rows('hvac/hvac_timeseries.csv') if r['controller'] == name)


@check(36, '2')
def _():
    base = (9 - 21) / 2 + 1.0
    return [base, 0.25 * base / 3, base + 5, 0.25 * (base + 6) / 3, 5.0]


@check(36, '3')
def _():
    return [len([r for r in rows('hvac/hvac_timeseries.csv') if r['controller'] == c]) for c in ('pid',)] + [max(float(r['max_abs_residual_kwh']) for r in rows('hvac/hvac_summary.csv'))]


@check(36, '4')
def _():
    return [(21 - 1.0) / 2 - 0.3, 21 - 2 * (6 + 0.3), (21 - 1.0) / (6 + 0.3)]


ALLOW[(36, '4')] = {'19': '本文の前提の初期室温 19 °C（hvac_capstone.py の初期値。式の値ではない）'}


@check(36, '5')
def _():
    out = []
    for c in ('pid', 'hysteresis', 'mpc'):
        out += [hv(c, 'energy_kwh'), hv(c, 'deviation_kh'), r2(c, 'sq_deviation_k2h')]
    return out


@check(36, '6')
def _():
    sw = rows('hvac/sweep.csv')
    return [2.0, 3.0] + [float(r['energy_kwh']) for r in sw if r['status'] == 'ok'] + [96 * 0.25 * 6 / 3, 96]


@fact(36, '6')
def _():
    sw = rows('hvac/sweep.csv')
    bad = [r for r in sw if r['status'] != 'ok']
    return len(bad) == 1 and bad[0]['resistance_k_per_kw'] == '-1.0' and bad[0]['energy_kwh'] == '' and 'finite and positive' in bad[0]['error']


@check(36, '7')
def _():
    e = {c: hv(c, 'energy_kwh') for c in ('pid', 'hysteresis', 'mpc')}
    s = {c: s2_exact(c) for c in e}
    j = {c: 30 * e[c] + 3 * s[c] for c in e}
    be = lambda a, b: 30 * (e[b] - e[a]) / (s[a] - s[b])
    return [j['pid'], j['hysteresis'], j['mpc'], hv('hysteresis', 'energy_kwh'), hv('pid', 'energy_kwh'), r2('pid', 'sq_deviation_k2h'), r2('hysteresis', 'sq_deviation_k2h'), be('pid', 'hysteresis'), be('pid', 'mpc')]


@check(36, '8')
def _():
    return [hv('pid', 'deviation_kh'), 96 * 0.25 * 6 / 3] + [cell('capstone-sweep/r_sweep.csv', 'deviation_kh', resistance_k_per_kw='1.0', controller=c) for c in ('mpc', 'pid')]


@check(36, '9')
def _():
    r = rows('thermal-native/thermal_closed_loop.csv')
    t0, q0 = float(r[0]['temperature_K']), float(r[0]['power_W'])
    euler = t0 + 10 * (10 * (283.15 - t0) + q0) / 1000
    rec = float(r[0]['next_temperature_K'])
    return [283.15 + 100 / 10, 293.15 - float(r[-1]['next_temperature_K']), float(r[-1]['power_W']), euler, rec, euler - rec, euler - t0, rec - t0]


# --- 検査 ---------------------------------------------------------------------------------------------------------------

SHAPE = {25: 6, 26: 5, 27: 5, 28: 5, 29: 6, 30: 6, 31: 7, 32: 6, 33: 5, 34: 5, 35: 5, 36: 9}   # 発展問題の前までの問題の数


def covered(n, pid):
    """(解答の数字のうち照合できたもの, 照合できなかったもの)。"""
    values = CHECKS[(n, pid)]() if (n, pid) in CHECKS else []
    hex_strings = HEX[(n, pid)]() if (n, pid) in HEX else []
    records = RECORDS.get((n, pid), {})
    allow = ALLOW.get((n, pid), {})
    ok, bad = [], []
    for t in new_tokens(n, pid):
        if any(matches(t, v) for v in values) or any(t in h for h in hex_strings) or t in records or t in allow:
            ok.append(t)
        else:
            bad.append(t)
    return values, ok, bad


class ChapterExercisesC(unittest.TestCase):
    maxDiff = None

    def test_shape(self):
        for n in FILES:
            intro, problems, answers = load(n)
            want = [str(i) for i in range(1, SHAPE[n] + 1)] + ['D']
            self.assertEqual(sorted(problems, key=lambda k: (k == 'D', k.zfill(2))), want, f'{n}: 問題の見出し')
            self.assertEqual(sorted(answers, key=lambda k: (k == 'D', k.zfill(2))), want, f'{n}: 解答の項目（発展の印と番号の行）')
            for pid, body in problems.items():
                self.assertGreater(len(body.strip()), 30, (n, pid))

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for n in FILES:
            _, problems, answers = load(n)
            for pid in answers:
                values, ok, bad = covered(n, pid)
                self.assertEqual(bad, [], f'{n}-{pid}: 解答の数字に対応する計算が無い（CHECKS・HEX・RECORDS に足すか、問題文に書いて与える）')
                tokens_in_answer = tokens(answers[pid])
                for v in values:
                    self.assertTrue(any(matches(t, v) for t in tokens_in_answer), f'{n}-{pid}: 計算した値 {v!r} が解答に書かれていない')
                verified += len(set(ok))
        self.assertGreaterEqual(verified, 280)         # 照合できた解答の数字（種類ごと）。下回れば、解答の数字が計算の外に出た

    def test_hex_strings_and_records(self):
        for (n, pid), make in HEX.items():
            _, _, answers = load(n)
            for h in make():
                self.assertIn(h.lower(), answers[pid].lower(), f'{n}-{pid}: 16 進・ハッシュ {h} が解答に無い')
        for (n, pid), recs in RECORDS.items():
            _, _, answers = load(n)
            for token, files in recs.items():
                self.assertIn(token, answers[pid], f'{n}-{pid}: {token} が解答に無い（RECORDS が古い）')
                self.assertTrue(any(token in read(f) for f in files), f'{n}-{pid}: {token} が記録 {files} に無い')
        for (n, pid), allowed in ALLOW.items():
            _, _, answers = load(n)
            for token, reason in allowed.items():
                self.assertIn(token, answers[pid], f'{n}-{pid}: {token} が解答に無い（ALLOW が古い）')
                self.assertTrue(reason, (n, pid, token))

    def test_facts(self):
        for (n, pid), fn in FACTS.items():
            self.assertTrue(fn(), f'{n}-{pid}')

    def test_audit_wording(self):
        """S188 の監査で直した言い回し。"""
        a33 = load(33)[2]['4'] + load(33)[2]['5']
        self.assertIn('192 kJ', a33)
        self.assertNotIn('0.6 倍', load(33)[2]['4'])
        text28 = read('book/exercises/28-controls.md')
        self.assertLess(text28.index('以下は問題 1〜5 の解答。'), text28.index('以下は発展問題の解答。'))
        self.assertNotIn('サーモスタットの故障だ', text28)
        self.assertIn('r_sweep.csv', load(36)[1]['5'])
        self.assertIn('陽的オイラー版', load(32)[2]['5'])
        self.assertIn('CI の記録に無い', load(26)[2]['3'])
        self.assertIn('0.2 s で 1.92e-9', load(27)[1]['D'])


def dump():
    for n in FILES:
        _, _, answers = load(n)
        for pid in answers:
            values, ok, bad = covered(n, pid)
            print(f'{n}-{pid}: values={[round(v, 6) for v in values]} unmatched={bad}')


if __name__ == '__main__':
    if '--dump' in sys.argv:
        dump()
    else:
        unittest.main()
