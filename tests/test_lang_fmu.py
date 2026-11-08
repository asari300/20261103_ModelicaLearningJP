"""Julia・Go・Zig（S023）と Elixir・Gleam（S024、NIF 経由）から C 製の熱 FMU（src/C/thermal-fmu）の共有ライブラリを呼ぶ例。

FMU を一時フォルダに作って共有ライブラリを取り出し、各言語の出力（60 刻みの室温）を 1 次遅れの解析解と比べる。
C 製の FMU は保持入力に対して厳密な更新をするので、差は丸め誤差の大きさ。mise の道具と cc が要る（validate_all.py --lang）。
"""
import math
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def expected():
    t_eq = 293.15 + 500.0 / 10.0
    return [t_eq + (293.15 - t_eq) * math.exp(-10.0 * (k + 1) * 10.0 / 1000.0) for k in range(60)]


class LangFmu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        fmu = Path(cls.tmp.name) / 'ThermalNative.fmu'
        subprocess.run([sys.executable, str(ROOT / 'src/C/thermal-fmu/build.py'), str(fmu)], check=True)
        with zipfile.ZipFile(fmu) as z:
            z.extract('binaries/linux64/ThermalNative.so', cls.tmp.name)
        cls.so = str(Path(cls.tmp.name) / 'binaries/linux64/ThermalNative.so')
        # Elixir・Gleam 用の NIF を、erl が示す erts の include でビルドする
        include = subprocess.run(['mise', 'exec', '--', 'erl', '-noshell', '-eval',
                                  'io:format("~s/erts-~s/include", [code:root_dir(), erlang:system_info(version)]), halt().'],
                                 capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL).stdout.strip()
        cls.nif = str(Path(cls.tmp.name) / 'thermal_fmu_nif')
        subprocess.run(['cc', '-shared', '-fPIC', '-O2', '-I', include, '-o', cls.nif + '.so',
                        str(ROOT / 'src/C/thermal-fmu-nif/thermal_fmu_nif.c'), '-ldl'], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_each_language_steps_the_c_fmu(self):
        cases = [  # (名前, 作業フォルダ, コマンド, 出力先)。Zig は std.debug.print なので stderr
            ('julia', ROOT, ['julia', 'src/Julia/thermal_fmu.jl', self.so], 'stdout'),
            ('go', ROOT / 'src/Go/thermal_fmu', ['go', 'run', '.', self.so], 'stdout'),
            ('zig', ROOT, ['zig', 'run', 'src/Zig/thermal_fmu.zig', '-lc', self.so], 'stderr'),
            ('elixir', ROOT, ['elixir', 'src/Elixir/thermal_fmu.exs'], 'stdout'),
            ('gleam', ROOT / 'src/Gleam/thermal_fmu', ['gleam', 'run', '--no-print-progress'], 'stdout'),
        ]
        env = {**os.environ, 'THERMAL_FMU_NIF': self.nif, 'THERMAL_FMU_SO': self.so}
        want = expected()
        for name, cwd, cmd, stream in cases:
            with self.subTest(name):
                done = subprocess.run(['mise', 'exec', '--', *cmd], cwd=cwd, capture_output=True, text=True,
                                      stdin=subprocess.DEVNULL, timeout=900, env=env)
                self.assertEqual(done.returncode, 0, done.stderr[-2000:])
                got = [float(line) for line in getattr(done, stream).split()]
                self.assertEqual(len(got), 60)
                self.assertLess(max(abs(a - b) for a, b in zip(got, want)), 1e-9)


if __name__ == '__main__':
    unittest.main()
