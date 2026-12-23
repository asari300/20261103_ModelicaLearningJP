"""25〜36 章の演習（book/exercises/25-*.md〜36-*.md、S188）の読み込み。見出しの型が 12 ファイルで少しずつ違うので、解答の区切りだけをここで吸収する。

問題は `## 問題N …` と `## 発展問題 …`、解答は `### 解答…` 以降の `N. …`（または `N: …`）の行と、発展の印（`発展.`・`発展の解答。`・`以下は発展問題の解答。`・`- 発展:`）より後。
数字を拾う・照合する仕組み（tokens・significant・matches）は tests/opt_ex_common.py のものをそのまま使う（挙動は変えない）。標準ライブラリだけ。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from opt_ex_common import ROOT, matches, significant, tokens  # noqa: E402,F401

EXDIR = ROOT / 'book/exercises'
FILES = {n: next(EXDIR.glob(f'{n}-*.md')) for n in range(25, 37)}
FLAG = re.compile(r'^(以下は発展問題の解答。|発展の解答。|発展[.．:：]|- 発展:)', re.M)
ITEM = re.compile(r'^(\d+)[.:：] (.*?)(?=^\d+[.:：] |\Z)', re.M | re.S)


def load(n):
    """(見出しの前の文, {問題の番号: 問題の文}, {問題の番号: 解答の文})。発展は 'D'。"""
    text = FILES[n].read_text(encoding='utf-8')
    head, _, rest = text.partition('\n### 解答')
    intro = head.split('\n## ', 1)[0]
    problems = {}
    for m in re.finditer(r'^## (?:問題(\d+)|発展問題)[^\n]*\n(.*?)(?=^## |^### |\Z)', head, re.M | re.S):
        problems[m.group(1) or 'D'] = m.group(2)
    body = rest.split('\n', 1)[1]
    body = re.split(r'^## |^\[本文に戻る\]', body, maxsplit=1, flags=re.M)[0]
    flag = FLAG.search(body)
    items_text, extra = (body[:flag.start()], body[flag.start():]) if flag else (body, '')
    answers = {m.group(1): m.group(2).strip() for m in ITEM.finditer(items_text)}
    if extra:
        answers['D'] = FLAG.sub('', extra, count=1).strip()
    return intro, problems, answers


def new_tokens(n, pid):
    """解答の数字のうち、問題の文・冒頭の文に書いて与えていないもの（有効数字のあるものだけ）。"""
    intro, problems, answers = load(n)
    given = {t.lstrip('-') for t in tokens(intro + problems[pid])}
    text = re.sub(r'`[0-9A-F]{2}(?: [0-9A-F]{2})*`', '', answers[pid])       # 16 進のバイト列（`00 01 …`）は数字として拾わない（HEX で見る）
    return [t for t in tokens(text) if significant(t) and t.lstrip('-') not in given]


if __name__ == '__main__':
    for n in sorted(FILES):
        intro, problems, answers = load(n)
        print(n, sorted(problems), sorted(answers))
        for pid in sorted(answers):
            print('  ', pid, new_tokens(n, pid))
