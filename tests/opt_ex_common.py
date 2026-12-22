"""最適化の「確かめる問い」（S174）の試験の共通部分。試験本体は test_optimization_exercises.py、段ごとの計算は opt_ex_l1.py・opt_ex_l2.py。

数字を拾う仕組み（tokens・significant・matches・parse）は S173 の test_solver_exercises.py のものをそのまま使う（挙動は変えない）。
標準ライブラリだけ、通信しない。
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/optimization', 'src/Python/figures', 'scripts'):
    sys.path.insert(0, str(ROOT / sub))

from test_solver_exercises import matches, parse, significant, tokens  # noqa: E402,F401


def registry():
    """(CHECKS, FACTS, check, fact)。check(pid) は問いの解答に書く数字の計算を、fact(pid) は解答の「理由」の事実の検査を登録する。"""
    checks, facts = {}, {}

    def check(pid):
        def reg(fn):
            checks[pid] = fn
            return fn
        return reg

    def fact(pid):
        def reg(fn):
            facts[pid] = fn
            return fn
        return reg
    return checks, facts, check, fact


def csv_value(rel, where, column):
    """data/ の CSV から、列の値が文字列で一致する最初の行の column（float）。"""
    with (ROOT / 'data' / rel).open(newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if all(row[k] == str(v) for k, v in where.items()):
                return float(row[column])
    raise KeyError((rel, where, column))


def log2(a, b):
    return math.log2(a / b)
