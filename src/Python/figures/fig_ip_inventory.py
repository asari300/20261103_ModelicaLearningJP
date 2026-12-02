#!/usr/bin/env python3
"""Chapter 34: how this repository treats third-party assets, counted from its own files (stdlib only).

Two small counts, both read from the repository and never from memory:

1. INVENTORY sorts the third-party assets that THIRD_PARTY_NOTICES.md and ADR-0005 name into three classes:
   bundled (the file is in the repository and the license text is kept), fetched only (used, not committed, not
   redistributed) and not bundled (no license grant was found, so nothing was committed).  Every entry carries a file and a
   string that must be in it, so the table cannot drift from the notices unnoticed.  The checks are properties (the license
   file of a bundled asset exists, the unlicensed skill is git-ignored, LICENSE is Apache-2.0), not counts of lines.
2. The license column of catalog/libraries.json (the same 15 records as chapter 16, read through fig_catalog_matrix): filled or
   null, and of the filled ones, with or without a note in the value.  null stays "unconfirmed" and is never filled in.

No network access, no legal conclusion: the figure says what the repository records, not what a license permits.
"""
import csv
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fig_catalog_matrix as cm  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'ip-inventory'
CHAPTERS = ('book/chapters/34-ip-cases.md', 'book/exercises/34-ip-cases.md')
RECORDED = ()

ROOT = svgplot.ROOT
NOTICES = 'THIRD_PARTY_NOTICES.md'
ADR = 'doc/adr/0005-license-apache-2.md'
BUNDLED, FETCHED, NOT_BUNDLED = 'bundled', 'fetched only', 'not bundled'
# (id, short ASCII label, class, license as the repository records it, license text kept in the repository (or ''),
#  file that records the asset, string that must be in that file)
INVENTORY = (
    ('mermaid', 'Mermaid (slides)', BUNDLED, 'MIT', 'slides/assets/MERMAID-LICENSE.txt', NOTICES, 'MERMAID-LICENSE.txt'),
    ('frontend-slides', 'frontend-slides (part)', BUNDLED, 'MIT', '.claude/skills/frontend-slides/LICENSE', NOTICES, 'frontend-slides'),
    ('visual-explainer', 'visual-explainer', BUNDLED, 'MIT', '.claude/skills/visual-explainer/LICENSE', NOTICES, 'PELE-LICENSE'),
    ('openfoam-config', 'OpenFOAM case files (3)', BUNDLED, 'GPL-3.0-or-later', 'src/OpenFOAM/solid-slab/OPENFOAM-COPYING', NOTICES, 'OPENFOAM-COPYING'),
    ('fmi2-headers', 'FMI 2 headers (3)', BUNDLED, 'BSD-2-Clause', 'src/C/thermal-fmu/include/fmi2Functions.h', ADR, 'fmi2'),
    ('reference-fmus', 'Reference FMUs', FETCHED, 'BSD-2-Clause', '', NOTICES, '元の条件を確認せず再配布しない'),
    ('precice-adapter', 'preCICE adapter', FETCHED, 'GPL-3.0', '', NOTICES, 'CIでソースからビルド'),
    ('openfoam-esi', 'OpenFOAM (apt)', FETCHED, 'GPL-3.0', '', NOTICES, 'aptで入れる'),
    ('python-deps', 'Python packages', FETCHED, 'per package', '', NOTICES, 'venvを成果物に含めない'),
    ('excalidraw-skill', 'excalidraw skill', NOT_BUNDLED, 'none found', '', NOTICES, 'LICENSE が無く'),
)
CLASSES = (BUNDLED, FETCHED, NOT_BUNDLED)
W, H = 640, 372
INK, MUTED, GRID = '#162236', '#33475b', '#d4dbe4'
BLUE, RED = '#1f6fb2', '#c1121f'


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def check_inventory():
    for key, _label, klass, _lic, kept, where, needle in INVENTORY:
        if klass not in CLASSES:
            raise AssertionError(f'{key}: unknown class {klass}')
        if needle not in read(where):
            raise AssertionError(f'{key}: {needle!r} is not in {where}')
        if klass == BUNDLED and not (ROOT / kept).is_file():
            raise AssertionError(f'{key}: bundled, but the license text {kept} is missing')
        if klass != BUNDLED and kept:
            raise AssertionError(f'{key}: only a bundled asset keeps a license text')
    first = next(line for line in read('LICENSE').splitlines() if line.strip())
    if 'Apache License' not in first or 'Version 2.0' not in read('LICENSE')[:400]:
        raise AssertionError('LICENSE is no longer the Apache License 2.0')
    if '.claude/skills/excalidraw-diagram/' not in read('.gitignore').splitlines():
        raise AssertionError('the unlicensed skill is no longer git-ignored')
    # the GPL-derived case files keep the upstream header, and the FMI headers keep the copyright holder
    for rel in ('constant/physicalProperties', 'system/fvSchemes', 'system/fvSolution'):
        if 'OpenFOAM' not in read('src/OpenFOAM/solid-slab/' + rel)[:400]:
            raise AssertionError(f'{rel} lost the OpenFOAM header')
    if 'Copyright' not in read('src/C/thermal-fmu/include/fmi2Functions.h'):
        raise AssertionError('fmi2Functions.h lost its copyright notice')


def class_counts():
    return {c: sum(1 for row in INVENTORY if row[2] == c) for c in CLASSES}


def catalog_license():
    """Filled or null, and of the filled ones, with or without a note (a parenthesis) in the value."""
    recs = cm.records()
    cm.check_against_build_catalog(recs)
    total = len(recs)
    filled = [r for r in recs if r['license'] is not None]
    if len(filled) != cm.counts(recs)['license'] or cm.bc.value(None) != '未確認':
        raise AssertionError('catalog license count differs from chapter 16')
    noted = [r for r in filled if '（' in r['license']]
    rows = []
    for r in recs:
        state = 'null' if r['license'] is None else ('noted' if '（' in r['license'] else 'plain')
        rows.append((r['id'], state))
    return {'total': total, 'filled': len(filled), 'null': total - len(filled),
            'noted': len(noted), 'plain': len(filled) - len(noted), 'rows': rows}


def build(out_dir):
    out_dir = Path(out_dir)
    check_inventory()
    n = class_counts()
    c = catalog_license()
    with (out_dir / 'inventory.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('id', 'class', 'license_as_recorded', 'license_text_kept_in', 'recorded_in'))
        for key, _label, klass, lic, kept, where, _needle in INVENTORY:
            w.writerow((key, klass, lic, kept, where))
    with (out_dir / 'catalog_license.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('id', 'license_column'))
        w.writerows(c['rows'])
    figure(out_dir / 'ip_inventory.svg', n, c)
    return {
        'n_bundled': str(n[BUNDLED]), 'n_fetched': str(n[FETCHED]), 'n_not_bundled': str(n[NOT_BUNDLED]),
        'n_assets': str(len(INVENTORY)),
        'cat_total': str(c['total']), 'cat_filled': str(c['filled']), 'cat_null': str(c['null']),
        'cat_noted': str(c['noted']), 'cat_plain': str(c['plain']),
    }


def figure(path, n, c):
    font = svgplot.FONT
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">',
        '<title>Third-party assets of this repository by class, and the license column of the catalog</title>',
        '<desc>Top: ten third-party assets in three columns: bundled with the license text kept, fetched only and not committed, '
        f'and not bundled because no license was found. Counts {n[BUNDLED]}, {n[FETCHED]}, {n[NOT_BUNDLED]}. Bottom: the license column of '
        f'the {c["total"]} catalog records: {c["plain"]} filled without a note, {c["noted"]} filled with a note, {c["null"]} null (unconfirmed).</desc>',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="24" y="28" font-size="15" font-weight="700" fill="{INK}" {font}>What the repository records about third-party assets</text>',
        f'<text x="24" y="48" font-size="12" fill="{MUTED}" {font}>counted from THIRD_PARTY_NOTICES.md, ADR-0005 and catalog/libraries.json; no legal conclusion</text>',
    ]
    cols = ((BUNDLED, 'bundled', 'license text kept', BLUE, ''), (FETCHED, 'fetched only', 'not committed', INK, '6 3'),
            (NOT_BUNDLED, 'not bundled', 'no license found', RED, '2 3'))
    x0, cw, gap, top, ch = 24, 190, 11, 62, 188
    for k, (klass, head, sub, color, dash) in enumerate(cols):
        x = x0 + k * (cw + gap)
        d = f' stroke-dasharray="{dash}"' if dash else ''
        p.append(f'<rect x="{x}" y="{top}" width="{cw}" height="{ch}" fill="#ffffff" stroke="{color}" stroke-width="2"{d}/>')
        p.append(f'<text x="{x + 10}" y="{top + 20}" font-size="13" font-weight="700" fill="{INK}" {font}>{escape(head)}: {n[klass]}</text>')
        p.append(f'<text x="{x + 10}" y="{top + 36}" font-size="11" fill="{MUTED}" {font}>{escape(sub)}</text>')
        items = [row for row in INVENTORY if row[2] == klass]
        for i, row in enumerate(items):
            y = top + 52 + i * 27
            p.append(f'<text x="{x + 10}" y="{y}" font-size="12" fill="{INK}" {font}>{escape(row[1])}</text>')
            p.append(f'<text x="{x + 10}" y="{y + 12}" font-size="10" fill="{MUTED}" {font}>{escape(row[3])}</text>')
    y0 = top + ch + 28
    p.append(f'<text x="24" y="{y0}" font-size="13" font-weight="700" fill="{INK}" {font}>catalog license column: {c["filled"]} of {c["total"]} filled</text>')
    size, step = 22, 28
    for i, (_id, state) in enumerate(c['rows']):
        x, y = 24 + i * step, y0 + 12
        if state == 'null':
            p.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="#ffffff" stroke="{RED}" stroke-width="2" stroke-dasharray="4 3"/>')
        else:
            p.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="{BLUE}" stroke="{BLUE}" stroke-width="2"/>')
            if state == 'noted':
                p.append(f'<circle cx="{x + size // 2}" cy="{y + size // 2}" r="4" fill="#ffffff"/>')
    ly = y0 + 12 + size + 18
    p.append(f'<text x="24" y="{ly}" font-size="11" fill="{MUTED}" {font}>solid: filled ({c["plain"]} plain). solid with dot: filled with a note ({c["noted"]}). dashed empty: null, unconfirmed ({c["null"]}).</text>')
    p.append('</svg>')
    svgplot.Path(path).write_bytes(('\n'.join(p) + '\n').encode('utf-8'))


def CLAIMS(values):
    v = values
    return [v['n_bundled'], v['n_fetched'], v['n_not_bundled'], v['n_assets'],
            v['cat_total'], v['cat_filled'], v['cat_null'], v['cat_noted'], v['cat_plain'],
            # S095: 1 桁の数字は別の場所の数字で隠れるので、章の文の形のまま 1 つの文字列で守る
            f"{v['n_assets']} 件を分けると、同梱 {v['n_bundled']}、取得だけ {v['n_fetched']}、同梱しない {v['n_not_bundled']}",
            f"{v['cat_total']} 件のうち、ライセンスの欄が埋まっているのは {v['cat_filled']}、空は {v['cat_null']}",
            f"注記（「README 記載」「要確認」など）が無いのは {v['cat_plain']}、ある {v['cat_noted']}"]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
