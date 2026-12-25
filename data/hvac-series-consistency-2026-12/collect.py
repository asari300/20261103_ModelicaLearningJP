"""hvac 掘り下げ資料 39 ページのページをまたぐ整合の点検（S243）で、一覧を機械で拾う。

使い方: .venv/bin/python data/hvac-series-consistency-2026-12/collect.py [本文のフォルダ] [出力先]
標準ライブラリだけ。omc・ネットワークを呼ばない。本文は読むだけで書き換えない。
出力: citations.csv（別のページを指す L 番号と数字が同じ行にある文）、
      unit_counts.csv（表記ゆれの数）、links.csv（前提・次・関連のリンクと戻りの有無）。
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEEP = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'book/deep-dive/hvac'
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent

PAGE = re.compile(r'(?<![A-Za-z0-9])L([123])-(\d+)(?![0-9])')
FILE_RE = re.compile(r'^l([123])-(\d+)-.*\.md$')


def page_id(name):
    m = FILE_RE.match(name)
    return f'L{m.group(1)}-{m.group(2)}' if m else None


def pages():
    out = {}
    for p in sorted(DEEP.glob('l[123]-*.md')):
        out[page_id(p.name)] = p
    return out


def strip_code(text):
    """コードブロックを空行に置き換える（行番号を保つ）。"""
    out, fence = [], False
    for ln in text.splitlines():
        if ln.lstrip().startswith('```'):
            fence = not fence
            out.append('')
            continue
        out.append('' if fence else ln)
    return out


def citations():
    rows = []
    files = list(pages().items()) + [('EX:' + p.stem, p) for p in sorted((DEEP / 'exercises').glob('*.md'))]
    for pid, path in files:
        own = pid if not pid.startswith('EX:') else None
        for no, ln in enumerate(strip_code(path.read_text(encoding='utf-8')), 1):
            refs = sorted({f'L{a}-{b}' for a, b in PAGE.findall(ln)} - {own})
            if not refs:
                continue
            rest = PAGE.sub('', ln)
            rest = re.sub(r'\]\([^)]*\)', ']', rest)
            if not re.search(r'\d', rest):
                continue
            rows.append([path.relative_to(DEEP).as_posix(), no, ' '.join(refs), ln.strip()])
    return rows


def unit_counts():
    rows = []
    for path in sorted(DEEP.rglob('*.md')):
        lines = strip_code(path.read_text(encoding='utf-8'))
        body = '\n'.join(lines)
        body = re.sub(r'`[^`\n]*`', '', body)
        rows.append([path.relative_to(DEEP).as_posix(), body.count('℃'), body.count('°C')])
    return rows


LINK = re.compile(r'\[([^\]]*)\]\(([^)#]*\.md)(?:#[^)]*)?\)')


def links():
    """各ページの本文の、別のページへのリンク（先のページ番号）と、戻りの有無。"""
    ps = pages()
    by_name = {p.name: pid for pid, p in ps.items()}
    out = {}
    for pid, p in ps.items():
        text = p.read_text(encoding='utf-8').split('\n## 出典')[0]
        tgt = set()
        for m in LINK.finditer(text):
            name = Path(m.group(2)).name
            if name in by_name and by_name[name] != pid:
                tgt.add(by_name[name])
        for a, b in PAGE.findall(text):
            if f'L{a}-{b}' != pid and f'L{a}-{b}' in ps:
                tgt.add(f'L{a}-{b}')
        out[pid] = tgt
    rows = []
    for pid, tgt in out.items():
        for t in sorted(tgt):
            rows.append([pid, t, 'yes' if pid in out[t] else 'no'])
    return rows


VERSION = re.compile(r'(omc|OpenModelica|MSL|Modelica|Buildings|AixLib)[ ]?v?(\d+\.\d+(?:\.\d+)?(?:-[a-z0-9.]+)?)')


def versions():
    """本文（## 出典より上）の、ライブラリの版の書き方を数える。"""
    rows = []
    for path in sorted(DEEP.rglob('*.md')):
        body = path.read_text(encoding='utf-8').split('\n## 出典')[0]
        for m in VERSION.finditer(body):
            rows.append([path.relative_to(DEEP).as_posix(), m.group(0), body[:m.start()].count('\n') + 1])
    return rows


def provenance():
    """data/hvac-*-omc/provenance.json の、版・ソルバー・未実行の書き方を表にする（読むだけ）。"""
    import json
    rows = []
    for path in sorted((ROOT / 'data').glob('hvac-*-omc/provenance.json')):
        d = json.loads(path.read_text(encoding='utf-8'))
        text = json.dumps(d, ensure_ascii=False)
        not_run = [k for k in d if k in ('not_run_in', 'not_run_with', 'ci_version_not_run')]
        rows.append([
            path.parent.name, d.get('omc', ''), d.get('msl', ''), d.get('modelica', '')[:12], d.get('buildings', ''),
            'yes' if 'getVersion' in text else 'no', 'yes' if 'solver' in text.lower() else 'no',
            not_run[0] if not_run else '', 'yes' if 'v12.1.0' in text else 'no', 'yes' if 'Buildings' in text else 'no'])
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    c = citations()
    with open(OUT / 'citations.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['file', 'line', 'refs', 'text'])
        w.writerows(c)
    u = unit_counts()
    with open(OUT / 'unit_counts.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['file', 'celsius_sign', 'degree_c'])
        w.writerows(u)
    k = links()
    with open(OUT / 'links.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['from', 'to', 'returns'])
        w.writerows(k)
    v = versions()
    with open(OUT / 'versions.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['file', 'text', 'line'])
        w.writerows(v)
    pv = provenance()
    with open(OUT / 'provenance_summary.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['folder', 'omc', 'msl', 'modelica', 'buildings', 'getVersion', 'solver_text', 'not_run_key', 'ci_buildings_v12_1_0', 'mentions_buildings'])
        w.writerows(pv)
    print('citations', len(c), 'unit files', len(u), 'links', len(k), 'one-way', sum(r[2] == 'no' for r in k))


if __name__ == '__main__':
    main()
