#!/usr/bin/env python3
"""package.mo の model の未知数と方程式を、本文の 03 章と同じ規則で数える（S079、標準ライブラリのみ）。

使い方: python3 src/Modelica/model_counts.py [package.mo]

数える規則（Modelica 言語仕様 3.6 の 4.7 節の「未知数の数 = 方程式の数」を、字面で数える範囲に絞ったもの）:
- 未知数: `parameter`・`constant`・`input` の付かない（`output` は数える） `Real`・`Boolean`・`Integer` の宣言（`der(x)` は x と別に数えない）
- 方程式: equation 節の `;` で区切った式。`when` は中の代入 1 本を 1 式と数える。`connect(...)` は別に集める
- 接続の式: 接続集合（端子の集まり）の大きさ k ごとに k 本（電位の等号 k-1 本と flow の和 1 本、仕様 9.2 節）

返り値の parameters と statements は、ノート（src/marimo/ch03_*.py）が一覧に使う。
shortcut: 正規表現で数えるので、配列・for・if 方程式・ネストしたクラスは扱わない。そういうモデルが要る章で作り直す。
"""
import re
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent / 'ModelicaLearningJP/package.mo'
DECL = re.compile(r'^\s*(parameter\s+|constant\s+|input\s+|output\s+|discrete\s+)?(Real|Boolean|Integer)\s+(\w+)')


def strip_annotation(text):
    """annotation(...) を括弧の対応で取り除く。"""
    out, i = [], 0
    while True:
        j = text.find('annotation', i)
        if j < 0:
            out.append(text[i:])
            return ''.join(out)
        out.append(text[i:j])
        k = text.index('(', j)
        depth = 0
        for k in range(k, len(text)):
            depth += (text[k] == '(') - (text[k] == ')')
            if depth == 0:
                break
        i = k + 1


def models(text):
    """package.mo の中の `  model 名 ... \n  end 名;` を {名前: 本体} で返す（字下げ 2 の model だけ）。"""
    return {m.group(1): m.group(2) for m in re.finditer(r'(?ms)^  model (\w+)[^\n]*\n(.*?)^  end \1;', text)}


def union_sets(connects):
    """connect(a, b) の組から、接続集合（端子の集合）を作る。"""
    sets = []
    for a, b in connects:
        merged = {a, b}
        for s in [s for s in sets if s & merged]:
            merged |= s
            sets.remove(s)
        sets.append(merged)
    return sets


def count_model(body):
    """model の本体（宣言と equation 節）を数える。返り値は辞書。"""
    head, _, eq = re.sub(r'//[^\n]*', '', strip_annotation(body)).partition('equation\n')
    unknowns = [m.group(3) for line in head.splitlines() if (m := DECL.match(line)) and (m.group(1) or '').strip() in ('', 'discrete', 'output')]
    states = sorted(set(re.findall(r'der\((\w+)\)', eq)))
    fixed = [n for n in states if re.search(rf'\b{n}\b\s*\([^)]*fixed\s*=\s*true', head)]
    eq = re.sub(r'(?s)\bwhen\b.*?\bthen\b(.*?)\bend when\s*;', r'\1', eq)
    statements = [s.strip() for s in eq.split(';') if s.strip()]
    connects = [tuple(x.strip() for x in re.fullmatch(r'connect\((.*)\)', s, re.S).group(1).split(',')) for s in statements if s.startswith('connect(')]
    plain = [s for s in statements if not s.startswith('connect(') and '=' in s]
    sets = union_sets(connects)
    parameters = [m.group(3) for line in head.splitlines() if (m := DECL.match(line)) and (m.group(1) or '').strip() == 'parameter']
    return {'unknowns': unknowns, 'parameters': parameters, 'statements': plain + [f'connect({", ".join(c)})' for c in connects], 'equations': len(plain), 'states': states, 'initial_conditions': len(fixed),
            'connection_sets': sorted(len(s) for s in sets), 'connection_equations': sum(len(s) for s in sets)}


def count_package(path=PACKAGE):
    return {name: count_model(body) for name, body in models(Path(path).read_text(encoding='utf-8')).items()}


if __name__ == '__main__':
    print('model | unknowns | equations | states | initial conditions | connection sets | connection equations')
    for name, c in count_package(sys.argv[1] if len(sys.argv) > 1 else PACKAGE).items():
        if c['unknowns'] or c['equations'] or c['connection_sets']:
            print(f"{name} | {len(c['unknowns'])} ({', '.join(c['unknowns'])}) | {c['equations']} | {len(c['states'])} | {c['initial_conditions']} | {c['connection_sets']} | {c['connection_equations']}")
