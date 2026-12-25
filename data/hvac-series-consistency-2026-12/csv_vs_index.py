"""doc/plan/hvac-deep-dive.csv（計画。直さない）と入口 index.md の一覧の、題・前提・確かめ方の食い違いを出す（S243）。

使い方: .venv/bin/python data/hvac-series-consistency-2026-12/csv_vs_index.py
読むだけ。標準ライブラリだけ。
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ID = re.compile(r'(?<![A-Za-z0-9])L[123]-\d+(?![0-9])')
plan = {r['ページ']: r for r in csv.DictReader(open(ROOT / 'doc/plan/hvac-deep-dive.csv', encoding='utf-8'))}
n = 0
for ln in (ROOT / 'book/deep-dive/hvac/index.md').read_text(encoding='utf-8').splitlines():
    m = re.match(r'\| (L[123]-\d+) \| \[([^\]]+)\]\([^)]+\) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|$', ln)
    if not m:
        continue
    pid, title, _, pre, how, _ = m.groups()
    r = plan[pid]
    diffs = []
    if title != r['題']:
        diffs.append(f"題 {r['題']} / {title}")
    if set(ID.findall(pre)) | set(re.findall(r'\d\d 章', pre)) != set(ID.findall(r['前提'])) | set(re.findall(r'\d\d 章', r['前提'])):
        diffs.append(f"前提 {r['前提']} / {pre}")
    if diffs:
        n += 1
        print(pid, ' | '.join(diffs))
print('pages that differ:', n)
