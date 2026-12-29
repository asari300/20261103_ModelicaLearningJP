#!/usr/bin/env python3
"""S290 audit: check that every quote of spec_checks.csv is in the text it names.  The texts are not committed: pass the three of them.

usage: verify_spec_quotes.py <spec 12 text> <guide technical-details text> [MSL folder]   (the texts are the stripped text of the pages fetched on 2026-12-30)
A comma in a quote is written as ';' (the table is a csv); the check compares after turning every ',' of the source into ';' and collapsing blanks.
A quote with ' ... ' is checked piece by piece.  `(…; …)` stands for the typographic dots of the spec.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def norm(s):
    s = re.sub(r'<[^>]+>', '', s)      # tags first: '&lt;' must not become a tag opener
    s = s.replace(',', ';').replace('\u2026', '...').replace('\u201c', '"').replace('\u201d', '"').replace('\u2019', "'").replace('&lt;', '<')
    return re.sub(r'\s+', ' ', s).strip().lower()


def main(spec, guide, msl):
    spec_t, guide_t = norm(Path(spec).read_text(encoding='utf-8')), norm(Path(guide).read_text(encoding='utf-8'))
    msl_t = {n: norm((Path(msl) / 'Blocks' / n).read_text(encoding='utf-8')) for n in ('Sources.mo', 'Types.mo')}
    bad = []
    for r in csv.DictReader(open(HERE / 'spec_checks.csv', encoding='utf-8')):
        src = r['source']
        text = spec_t if src.startswith('Modelica') else guide_t if src.startswith('OpenModelica') else msl_t[src.split('Blocks/')[1].split(':')[0]]
        for piece in re.split(r' \.\.\. ', r['quoted words']):
            for sub in re.split(r' / ', piece):
                q = norm(sub.replace('(…; …)', '(…, …)'))
                if q and q not in text:
                    bad.append((src, r['section'], q[:80]))
    print('rows', sum(1 for _ in csv.DictReader(open(HERE / 'spec_checks.csv', encoding='utf-8'))), 'not found', len(bad))
    for b in bad:
        print(' ', b)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:4]))
