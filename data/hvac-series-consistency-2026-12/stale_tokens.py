"""監査で消えた数値の語（前の本文にあり、今の本文に無い）が、別のページに残っていないかを拾う（S243）。

使い方: .venv/bin/python data/hvac-series-consistency-2026-12/stale_tokens.py [出力 CSV]
各ページの最初のコミットの本文と今の本文を比べ、前にだけある小数・単位つきの語を集め、
ほかの hvac のページ・演習がその語を含む行を一覧にする。git の履歴を読むだけ。
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEEP = ROOT / 'book/deep-dive/hvac'
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'stale_tokens.csv'
TOK = re.compile(r'(?<![\w.])-?\d+\.\d{2,}(?![\w.])|(?<![\w.])\d{4,}(?:\.\d+)?(?![\w.])')


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def tokens(text):
    text = re.sub(r'\[\d+\]', '', text)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    return set(TOK.findall(text))


def main():
    files = sorted(p for p in DEEP.rglob('*.md') if p.name != 'index.md')
    now = {p: p.read_text(encoding='utf-8') for p in files}
    rows = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        first = git('log', '--diff-filter=A', '--format=%H', '--', rel).split()
        if not first:
            continue
        old = git('show', f'{first[-1]}:{rel}')
        gone = sorted(tokens(old) - tokens(now[p]))
        for tok in gone:
            for q in files:
                if q == p:
                    continue
                for no, ln in enumerate(now[q].splitlines(), 1):
                    if re.search(r'(?<![\w.])' + re.escape(tok) + r'(?![\w.])', ln):
                        sid = re.match(r'l(\d)-(\d+)-', p.name)
                        pid = f'L{sid.group(1)}-{sid.group(2)}' if sid else ''
                        mention = 'yes' if pid and re.search(pid + r'(?!\d)', ln) else 'no'
                        rows.append([p.relative_to(DEEP).as_posix(), tok, q.relative_to(DEEP).as_posix(), no, mention, ln.strip()[:200]])
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['source_page', 'removed_token', 'other_file', 'line', 'mentions_source', 'text'])
        w.writerows(rows)
    print('rows', len(rows))


if __name__ == '__main__':
    main()
