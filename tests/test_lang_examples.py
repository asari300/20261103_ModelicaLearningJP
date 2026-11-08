"""src/{Julia,Zig,Go,Elixir,Gleam} の RC オイラー例が data/basics/basics.csv の rc_numeric 列と一致するか（S007）。

道具は mise.toml の版。`mise exec --` で呼ぶので、mise と各言語の導入が要る（validate_all.py --lang）。
"""
import csv
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# (名前, 作業フォルダ, コマンド, 出力先)。Zig は std.debug.print なので stderr（src/Zig/rc_euler.zig の shortcut）
CASES = [
    ('julia', ROOT, ['julia', 'src/Julia/rc_euler.jl'], 'stdout'),
    ('zig', ROOT, ['zig', 'run', 'src/Zig/rc_euler.zig'], 'stderr'),
    ('go', ROOT / 'src/Go/rc_euler', ['go', 'run', '.'], 'stdout'),
    ('elixir', ROOT, ['elixir', 'src/Elixir/rc_euler.exs'], 'stdout'),
    ('gleam', ROOT / 'src/Gleam/rc_euler', ['gleam', 'run', '--no-print-progress'], 'stdout'),
]


class LangExamples(unittest.TestCase):
    def test_each_language_reproduces_python_euler(self):
        with (ROOT / 'data/basics/basics.csv').open(encoding='utf-8') as f:
            expected = [float(row['rc_numeric']) for row in csv.DictReader(f)]
        for name, cwd, cmd, stream in CASES:
            with self.subTest(name):
                done = subprocess.run(['mise', 'exec', '--', *cmd], cwd=cwd, capture_output=True, text=True,
                                      stdin=subprocess.DEVNULL, timeout=600)
                self.assertEqual(done.returncode, 0, done.stderr[-2000:])
                got = [float(line) for line in getattr(done, stream).split()]
                self.assertEqual(len(got), len(expected))
                # 同じ演算順の IEEE 754 倍精度なのでビット単位で一致する（2026-11-08 に 5 言語で確認）
                self.assertEqual(got, expected)


if __name__ == '__main__':
    unittest.main()
