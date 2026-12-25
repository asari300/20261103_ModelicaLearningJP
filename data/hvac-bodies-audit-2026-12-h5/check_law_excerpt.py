#!/usr/bin/env python3
"""Check that every sentence of data/hvac-comfort-ref/law_excerpt.txt for [1] and [2] is a verbatim part of the e-Gov response it names (S234).

usage: python3 check_law_excerpt.py <law 427AC0000000053 json> <ordinance 428M60000C00001 json> [out.csv]

The two JSON files are the responses of
  https://laws.e-gov.go.jp/api/2/law_data/427AC0000000053?response_format=json   (the Act, [1083])
  https://laws.e-gov.go.jp/api/2/law_data/428M60000C00001?response_format=json   (the ordinance, [1084])
fetched with a plain `curl -sL` on 2026-12-25 (one request each; the files are not kept in the repository, only the outcome in law_check.csv).  Whitespace is ignored on both sides,
and up to 8 leading characters of an excerpt line (the number of the item or paragraph that e-Gov keeps in a separate node) may be skipped.  The part [3] of the excerpt (the order
of the 衛生法施行令, [1017]) is not checked: that response was not fetched again in this audit.  Standard library only.
"""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

EXCERPT = Path(__file__).resolve().parents[1] / 'hvac-comfort-ref/law_excerpt.txt'


def text(n):
    if isinstance(n, str):
        return n
    if isinstance(n, dict):
        return ''.join(text(c) for c in n.get('children', []))
    return ''.join(text(c) for c in n)


def load(path):
    raw = Path(path).read_bytes()
    d = json.loads(raw)
    return re.sub(r'\s+', '', text(d['law_full_text'])), d['revision_info']['law_revision_id'], hashlib.sha256(raw).hexdigest()


def main(a, b, out=None):
    resp = {1: ('1083',) + load(a), 2: ('1084',) + load(b)}
    cur, rows = None, []
    for ln in EXCERPT.read_text(encoding='utf-8').split('\n')[1:]:
        s = ln.strip()
        if not s:
            continue
        m = re.match(r'^\[(\d)\]', s)
        if m:
            cur = int(m.group(1))
            continue
        if cur not in resp:
            continue
        body = re.sub(r'\s+', '', s)
        which, target, revision, digest = resp[cur]
        found = any(body[k:] in target for k in range(8))
        if not found and '（…）' in body:
            found = all(p in target for p in body.split('（…）') if p)
        rows.append((which, revision, digest, body[:24], int(found)))
    if out:
        with open(out, 'w', newline='', encoding='utf-8') as fh:
            w = csv.writer(fh, lineterminator='\n')
            w.writerow(('response', 'revision', 'sha256_of_response', 'excerpt_head', 'found_verbatim'))
            w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == '__main__':
    main(*sys.argv[1:4])
