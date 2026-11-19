#!/usr/bin/env python3
"""book/ の棚卸し。リポジトリ直下で `python3 doc/sessions/S047-book-plan/inventory.py [--md]`（標準ライブラリのみ）。

数え方（doc/plan/book.md の 2 節と同じ）:
  行      wc -l と同じ（改行の数）
  字      コードブロック・Sources・表の行を除いた本文の文字数（空白と改行を除く）
  H2      `## ` の数。build_slides.py はこれを 1 枚のスライドにする
  H3      `### ` の数。スライドにならず、直前の H2 の枚に入る
  図      ```mermaid の数
  画      `![` の数（画像の埋め込み）
  結果図  data/ 以下の .svg/.png/.csv へのリンクの数（本文からその図・表に行けるか）
  数値行  コード・Sources 以外で「数字+単位」を含む行の数
  コマンド コードブロックとインラインコードの中の python/omc/cargo/mise/sh/unittest の実行形の数
  出典    本文中の外部 URL の異なる数（Sources 節を含む）
  未確認  「未確認」の出現数
  コード  ../../src|tests|scripts|data|catalog へのリンクの異なる数
  演習問  対応する演習ファイルの問の数（`## 問題*`・`## 発展問題`・`## 追加課題`・`## n.`・`## 熱FMU追試` と、見出しの前の本問）
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
UNIT = re.compile(r'\d\s?(?:K|W|kW|J|kJ|MJ|s|秒|h|kWh|Pa|kPa|kg/s|kg|m|V|Hz|℃|°C|%|Ω|F|N)(?![A-Za-z])')
CMD = re.compile(r'(?:python3?|\.venv\S*/bin/python|omc|cargo|mise run|sh scripts/\S+|rumoca|blockMesh|foamRun)\s+[-\w./:=]+')
FENCE = re.compile(r'^```(\w*)\n(.*?)^```\n?', re.M | re.S)
URL = re.compile(r'https?://[^\s)>\]]+')


def split_sources(t):
    m = re.search(r'^## Sources\n', t, re.M)
    if not m:
        return t, ''
    rest = t[m.end():]
    n = re.search(r'^## ', rest, re.M)
    end = m.end() + (n.start() if n else len(rest))
    return t[:m.start()] + t[end:], t[m.start():end]


def exercise_count(p):
    if not p:
        return 0
    t = p.read_text(encoding='utf-8')
    heads = re.findall(r'^## (問題|発展問題|追加課題|追加演習|\d+\.|熱FMU追試)', t, re.M)
    body = 0 if re.search(r'^## (問題|\d+\.)', t, re.M) else 1
    return len(heads) + body


def inventory():
    ex = {int(p.stem[:2]): p for p in (ROOT / 'book/exercises').glob('[0-9][0-9]*.md')}
    rows = []
    for p in sorted((ROOT / 'book/chapters').glob('[0-9][0-9]-*.md')):
        t = p.read_text(encoding='utf-8')
        n = int(p.stem[:2])
        main, src = split_sources(t)
        codes = FENCE.findall(main)
        prose = FENCE.sub('', main)
        lines = [l for l in prose.splitlines() if l.strip() and not l.startswith(('#', '|'))]
        chars = sum(len(re.sub(r'\s', '', l)) for l in lines)
        nums = sum(1 for l in lines if UNIT.search(l))
        cmds = sum(len(CMD.findall(c)) for _, c in codes if _ != 'mermaid') + sum(len(CMD.findall(m)) for m in re.findall(r'`[^`\n]+`', prose))
        rows.append(dict(
            n=n, name=p.stem[3:], 行=t.count('\n'), 字=chars,
            H2=len(re.findall(r'^## ', t, re.M)), H3=len(re.findall(r'^### ', t, re.M)),
            図=len(re.findall(r'^```mermaid', t, re.M)), 画=len(re.findall(r'!\[', t)),
            結果図=len(set(re.findall(r'\]\((?:\.\./)+data/[^)#]+\.(?:svg|png|csv)', t))),
            数値行=nums, コマンド=cmds, 出典=len(set(URL.findall(t))), 未確認=t.count('未確認'),
            コード=len(set(re.findall(r'\]\((\.\./\.\./(?:src|tests|scripts|data|catalog)[^)#]*)', t))),
            演習問=exercise_count(ex.get(n)),
        ))
    return rows


if __name__ == '__main__':
    rows = inventory()
    keys = ['n', 'name', '行', '字', 'H2', 'H3', '図', '画', '結果図', '数値行', 'コマンド', '出典', '未確認', 'コード', '演習問']
    if '--md' in sys.argv:
        print('| ' + ' | '.join(keys) + ' |')
        print('|' + '---|' * len(keys))
        for r in rows:
            print('| ' + ' | '.join(str(r[k]) for k in keys) + ' |')
    else:
        print(*keys)
        for r in rows:
            print(*[r[k] for k in keys])
    print('合計', *[sum(r[k] for r in rows) for k in keys[2:]])
