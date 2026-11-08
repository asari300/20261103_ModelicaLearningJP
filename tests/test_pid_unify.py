"""hvac_capstone の PID が extended.PID と同じ動きをすること（監査 9、S028）。

以前は hvac_capstone が自前の PID を持ち、extended.PID と次の点で違った:
1. 初回の微分項: 自前は previous_error = 0 から始めて初回に 0.1 × 2 K / 0.25 h = 0.8 kW の微分のキックがあり、extended.PID は初回は 0。
2. 飽和したとき: 自前は「積分を足した仮の raw」を出力に使い、extended.PID は「足すかどうかを決めた後の積分」で出力を計算する。
   同じ入力の列を与えると、初回と、飽和する 2 点（ステップ 47・74、0 始まり）で出力が違った。
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/controls'))
sys.path.insert(0, str(ROOT / 'src/Python/examples'))
import hvac_capstone as h  # noqa: E402
from extended import PID  # noqa: E402


def closed_loop_with_extended_pid():
    """hvac_capstone と同じ室・外気・内部負荷で、extended.PID だけを調節器に使った閉ループ。"""
    import math
    pid = PID(2.0, 0.4, 0.1, out_max=h.MAX_HEAT)
    temperature, heats = 19.0, []
    for n in range(96):
        time = n * h.DT
        outdoor = 5 + 4 * math.sin(2 * math.pi * (time - 8) / 24)
        internal = 0.3 + (0.7 if 8 <= time < 18 else 0.0)
        heat = pid.step(h.SETPOINT, temperature, h.DT)
        heats.append(heat)
        temperature += h.DT * ((outdoor - temperature) / h.R + internal + heat) / h.CAPACITY
    return heats


class PidUnifyTest(unittest.TestCase):
    def test_default_output_limit_is_still_one(self):
        pid = PID(1.0, 0.0)
        self.assertEqual(pid.step(24, 21.5, 1), 1)             # 2.5 は 1 に切る
        self.assertEqual(pid.step(24, 21.5, 1, mode='manual', manual=5), 1)
        self.assertEqual(PID(1.0, 0.0, out_max=6).step(24, 21.5, 1), 2.5)

    def test_output_limit_must_be_positive_and_finite(self):
        for bad in (0, -1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                PID(1.0, 0.0, out_max=bad)

    def test_capstone_pid_follows_extended_pid(self):
        heats = closed_loop_with_extended_pid()
        rows = h.simulate('pid')
        for n, (row, expected) in enumerate(zip(rows, heats)):
            self.assertAlmostEqual(row['heat_kw'], expected, places=12, msg=f'step {n}')

    def test_first_step_has_no_derivative_kick(self):
        # 室温 19 ℃、設定 21 ℃: 2.0 × 2 + 0.4 × (2 × 0.25) = 4.2 kW（微分項は初回は 0）
        self.assertAlmostEqual(h.simulate('pid')[0]['heat_kw'], 4.2, places=12)


if __name__ == '__main__':
    unittest.main()
