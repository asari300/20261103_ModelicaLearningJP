#!/usr/bin/env python3
"""Chapter 24: read the SSP example of this repository as text and draw its ZIP tree and its connection (stdlib only).

The inputs are the real files src/Python/ssp/SystemStructure.ssd, resources/parameters.ssv and resources/mapping.ssm, and
the tuple FILES and the validate() function of src/Python/ssp/build_ssp.py.  Nothing is built or run here: no .ssp is
written, the reference FMU is not fetched, no co-simulation is started, no schema is loaded.  The FMU of the archive is
not in the repository (scripts/fetch_reference_fmu.py fetches it with a pinned SHA-256), so only the three XML files can
be counted and measured.  The module parses them with xml.etree, counts the SSD elements, checks that the SSV and SSM
agree with the SSD, counts the checks that validate() makes, and draws one SVG:

    ssp_tree.svg   the 4 ZIP entries and the SSD (2 components, 1 connection, 1 parameter binding)

The ZIP rules of the SSP 2.0 packaging chapter (which entry is MUST, which prefix is MAY) are transcribed below from
docs/3___packaging.adoc of the ssp-standard v2.0 tag.  What CI ran is copied into RECORDED.
"""
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

import svgplot

TOPIC = 'ssp-tree'
CHAPTERS = ('book/chapters/24-ssp.md', 'book/exercises/24-ssp.md')
# copied from CI records; the strings must appear in the record file
RECORDED = (
    ('SSP: PASS=5 FAIL=0 SKIP=0 EXPECTED_FAIL=0', 'log/work/2026-12-02-s087-book-p13-ch24.md', 'run 46887221268'),
    ('SSP references verified; XSD not checked', 'log/work/2026-12-02-s087-book-p13-ch24.md', 'run 46887221268'),
    ('test_rejects_connection_between_different_units (test_ssp_units.SSPUnitsTest.test_rejects_connection_between_different_units) ... ok', 'log/work/2026-12-02-s087-book-p13-ch24.md', 'run 46887221268'),
)

ROOT = svgplot.ROOT
SSP_DIR = ROOT / 'src/Python/ssp'
SSD = SSP_DIR / 'SystemStructure.ssd'
SSV = SSP_DIR / 'resources/parameters.ssv'
SSM = SSP_DIR / 'resources/mapping.ssm'
BUILD = SSP_DIR / 'build_ssp.py'

NS = {
    'ssd': 'http://ssp-standard.org/SSP1/SystemStructureDescription',
    'ssc': 'http://ssp-standard.org/SSP1/SystemStructureCommon',
    'ssv': 'http://ssp-standard.org/SSP1/SystemStructureParameterValues',
    'ssm': 'http://ssp-standard.org/SSP1/SystemStructureParameterMapping',
}
# SSP 2.0, 3___packaging.adoc: the rule for each kind of ZIP entry (prefix, rule)
SPEC_RULES = (
    ('SystemStructure.ssd (root)', 'MUST'),
    ('other *.ssd at the root', 'MAY'),
    ('resources/', 'MAY'),
    ('extra/', 'MAY'),
    ('documentation/', 'MAY'),
    ('any other prefix', 'reserved'),
)
# validate(): each check, the exception text it raises, and the group it belongs to
GROUPS = (
    ('ZIP', ('unexpected, missing, or duplicate archive entries', 'unsafe archive path')),
    ('XML', ('incorrect XML root', 'expected SSP 2.0')),
    ('FMU', ('expected FMI 2 Co-Simulation',)),
    ('component', ('expected two unique components', 'missing FMU reference', 'connector does not match FMU',
                   'connector unit does not match FMU (including unspecified)')),
    ('connection', ('missing connection', 'invalid connection endpoint', 'connection unit mismatch')),
    ('parameter', ('invalid parameter binding', 'invalid mapping reference', 'empty mapping', 'invalid mapped parameter')),
)
W, H = 640, 430
INK, MUTED, GRID = '#162236', '#33475b', '#d4dbe4'
BLUE, TEAL, RED = '#1f6fb2', '#2a9d8f', '#c1121f'


def q(tag):
    prefix, name = tag.split(':')
    return '{%s}%s' % (NS[prefix], name)


def line_of(text, pattern):
    m = re.search(pattern, text)
    if not m:
        raise AssertionError(f'{pattern!r} not found')
    return text.count('\n', 0, m.start()) + 1


def read_files():
    """The ZIP entries that build_ssp.py writes, in its order, and the line of FILES."""
    text = BUILD.read_text(encoding='utf-8')
    m = re.search(r"FILES = \(([^)]*)\)", text)
    files = tuple(re.findall(r"'([^']+)'", m.group(1)))
    return files, line_of(text, r'FILES = \('), text


def read_checks(text):
    """The raise lines of validate(): the check text and the line.  validate() ends where main() starts."""
    start = text.index('def validate(')
    body = text[start:text.index('def main(')]
    first = text.count('\n', 0, start) + 1
    out = []
    for i, line in enumerate(body.splitlines()):
        m = re.search(r"raise ValueError\('([^']+)'\)", line)
        if m:
            out.append((m.group(1), first + i))
    return out


def count_ssd():
    text = SSD.read_text(encoding='utf-8')
    root = ET.fromstring(text)
    counts = {
        'System': len(list(root.iter(q('ssd:System')))),
        'Component': len(list(root.iter(q('ssd:Component')))),
        'Connector': len(list(root.iter(q('ssd:Connector')))),
        'Connection': len(list(root.iter(q('ssd:Connection')))),
        'ParameterBinding': len(list(root.iter(q('ssd:ParameterBinding')))),
        'ParameterMapping': len(list(root.iter(q('ssd:ParameterMapping')))),
    }
    return text, root, counts


def build(out_dir):
    out_dir = Path(out_dir)
    files, l_files, build_text = read_files()
    ssd_text, ssd, counts = count_ssd()
    ssv, ssm = ET.parse(SSV).getroot(), ET.parse(SSM).getroot()
    # 1. the archive: exactly the SSD at the root plus three entries under resources/ (the SSP 2.0 prefix for bundled files)
    if files != ('SystemStructure.ssd', 'resources/Feedthrough.fmu', 'resources/parameters.ssv', 'resources/mapping.ssm'):
        raise AssertionError(f'FILES changed: {files}')
    # 2. the SSD: 1 system, 2 components of one FMU, 1 connector each, 1 connection first(output) -> second(input), 1 binding
    if counts != {'System': 1, 'Component': 2, 'Connector': 2, 'Connection': 1, 'ParameterBinding': 1, 'ParameterMapping': 1}:
        raise AssertionError(f'the SSD changed: {counts}')
    comps = {c.get('name'): c for c in ssd.iter(q('ssd:Component'))}
    if {c.get('source') for c in comps.values()} != {files[1]}:
        raise AssertionError('both components must reference the one FMU')
    con = next(ssd.iter(q('ssd:Connection')))
    ends = (con.get('startElement'), con.get('startConnector'), con.get('endElement'), con.get('endConnector'))
    if ends != ('first', 'Float64_continuous_output', 'second', 'Float64_continuous_input'):
        raise AssertionError(f'the connection changed: {ends}')
    kinds = {c.get('name'): c.get('kind') for c in ssd.iter(q('ssd:Connector'))}
    if kinds != {'Float64_continuous_output': 'output', 'Float64_continuous_input': 'input'}:
        raise AssertionError(f'the connectors changed: {kinds}')
    # 3. the binding: the SSV file and the SSM file named in the SSD are the two files of the archive, on component first only
    binding = next(ssd.iter(q('ssd:ParameterBinding')))
    mapping = binding.find(q('ssd:ParameterMapping'))
    if (binding.get('source'), mapping.get('source')) != (files[2], files[3]):
        raise AssertionError('the binding does not name the archive files')
    if next(comps['first'].iter(q('ssd:ParameterBinding')), None) is not binding or list(comps['second'].iter(q('ssd:ParameterBinding'))):
        raise AssertionError('the binding must sit on component first only')
    params = [(p.get('name'), p.find(q('ssv:Real')).get('value')) for p in ssv.iter(q('ssv:Parameter'))]
    entries = [(e.get('source'), e.get('target')) for e in ssm.iter(q('ssm:MappingEntry'))]
    if params != [('gainSetting', '2.0')] or entries != [('gainSetting', 'Float64_fixed_parameter')]:
        raise AssertionError(f'SSV or SSM changed: {params} {entries}')
    # 4. every SSD, SSV and SSM carries version 2.0
    if {e.get('version') for e in (ssd, ssv, ssm)} != {'2.0'}:
        raise AssertionError('expected SSP 2.0 in all three documents')
    # 5. the checks of validate(): each text appears once and the groups cover all of them
    checks = read_checks(build_text)
    texts = [t for t, _ in checks]
    if sorted(texts) != sorted(t for _, g in GROUPS for t in g) or len(set(texts)) != len(texts):
        raise AssertionError(f'validate() changed: {texts}')
    line_of_check = dict(checks)
    # 6. what validate() does not do: it runs nothing, and the XSD runs only with --xsd
    if re.search(r'subprocess|simulate|fmpy|doStep', build_text, re.I):
        raise AssertionError('build_ssp.py now seems to run something')
    l_xsd = line_of(build_text, r'(?m)^\s+if xsd:')
    l_main = line_of(build_text, r'def main\(')

    sizes = {files[0]: SSD.stat().st_size, files[2]: SSV.stat().st_size, files[3]: SSM.stat().st_size}
    tree = (
        (files[0], 'ssd', 'SystemStructure.ssd', 'MUST'),
        ('resources/', 'dir', '', 'MAY'),
        (files[1], 'fmu', '', 'MAY'),
        (files[2], 'ssv', 'src/Python/ssp/resources/parameters.ssv', 'MAY'),
        (files[3], 'ssm', 'src/Python/ssp/resources/mapping.ssm', 'MAY'),
    )
    with (out_dir / 'ssp_tree.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('seq', 'zip_entry', 'kind', 'bytes_in_repo', 'spec_rule', 'in_repo'))
        for i, (name, kind, src, rule) in enumerate((t for t in tree if t[1] != 'dir'), 1):
            w.writerow((i, name, kind, sizes.get(name, ''), rule, 'yes' if name in sizes else 'no (fetched, SHA-256 pinned)'))
    elements = (
        ('System', counts['System']), ('Component', counts['Component']), ('Connector', counts['Connector']),
        ('Connection', counts['Connection']), ('ParameterBinding', counts['ParameterBinding']),
        ('ParameterMapping (in ssd)', counts['ParameterMapping']), ('Parameter (in ssv)', len(params)),
        ('MappingEntry (in ssm)', len(entries)),
    )
    with (out_dir / 'ssd_elements.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('element', 'count'))
        w.writerows(elements)
    tree_svg(out_dir / 'ssp_tree.svg', sizes, counts, len(checks), files)
    by_group = {g: len(ts) for g, ts in GROUPS}
    ssd_lines = ssd_text.splitlines()
    return {
        'n_entries': str(len(files)), 'n_xml': str(len(sizes)), 'n_system': str(counts['System']),
        'n_component': str(counts['Component']), 'n_connector': str(counts['Connector']),
        'n_connection': str(counts['Connection']), 'n_binding': str(counts['ParameterBinding']),
        'n_checks': str(len(checks)), 'n_ssd_lines': str(len(ssd_lines)),
        'b_ssd': str(sizes[files[0]]), 'b_ssv': str(sizes[files[2]]), 'b_ssm': str(sizes[files[3]]),
        'l_files': str(l_files), 'l_xsd': str(l_xsd), 'l_main': str(l_main),
        'l_entries': str(line_of_check['unexpected, missing, or duplicate archive entries']),
        'l_unit': str(line_of_check['connector unit does not match FMU (including unspecified)']),
        'l_mismatch': str(line_of_check['connection unit mismatch']),
        'l_two': str(line_of_check['expected two unique components']),
        'l_endpoint': str(line_of_check['invalid connection endpoint']),
        'l_mapped': str(line_of_check['invalid mapped parameter']),
        'l_ssd_first': str(line_of(ssd_text, r'<ssd:Component name="first"')),
        'l_ssd_second': str(line_of(ssd_text, r'<ssd:Component name="second"')),
        'l_ssd_connection': str(line_of(ssd_text, r'<ssd:Connection ')),
        'l_ssd_binding': str(line_of(ssd_text, r'<ssd:ParameterBinding')),
        **{f'g_{g}': str(n) for g, n in by_group.items()},
    }


def row(p, x, y, w, name, note, color, dash=''):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    p.append(f'<rect x="{x}" y="{y}" width="{w}" height="26" fill="#ffffff" stroke="{color}" stroke-width="2"{d}/>')
    p.append(f'<text x="{x + 8}" y="{y + 18}" font-size="13" fill="{INK}" {svgplot.FONT}>{escape(name)}</text>')
    if note:
        p.append(f'<text x="{x + w - 8}" y="{y + 18}" font-size="12" fill="{MUTED}" text-anchor="end" {svgplot.FONT}>{escape(note)}</text>')


def tree_svg(path, sizes, counts, n_checks, files):
    font = svgplot.FONT
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">',
        '<title>The SSP example: 4 ZIP entries and the system structure they describe</title>',
        '<desc>Left, the ZIP tree: SystemStructure.ssd at the root and, under resources/, Feedthrough.fmu (not in the repository), '
        'parameters.ssv and mapping.ssm. Right, the system structure of SystemStructure.ssd: component first with its binding to '
        'the two parameter files and an output connector, one connection to the input connector of component second. Both '
        'components use the one FMU.</desc>',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="24" y="28" font-size="15" font-weight="700" fill="{INK}" {font}>SSP example: ZIP tree and system structure</text>',
        f'<text x="24" y="48" font-size="12" fill="{MUTED}" {font}>read from the files; no archive is built and nothing is simulated</text>',
        f'<text x="24" y="82" font-size="13" font-weight="700" fill="{MUTED}" {font}>ZIP entries ({len(files)})</text>',
    ]
    x, w = 16, 288
    row(p, x, 94, w, '(archive root)', '', GRID)
    row(p, x + 12, 126, w - 12, files[0], f'{sizes[files[0]]} B', BLUE)
    row(p, x + 12, 158, w - 12, 'resources/', '', GRID)
    row(p, x + 32, 190, w - 32, 'Feedthrough.fmu', 'not in repo', RED, '6 3')
    row(p, x + 32, 222, w - 32, 'parameters.ssv', f'{sizes[files[2]]} B', TEAL)
    row(p, x + 32, 254, w - 32, 'mapping.ssm', f'{sizes[files[3]]} B', TEAL)
    p.append(f'<text x="24" y="312" font-size="12" fill="{MUTED}" {font}>blue, teal: XML read here</text>')
    p.append(f'<text x="24" y="330" font-size="12" fill="{MUTED}" {font}>red dashed: FMU, fetched (SHA-256)</text>')
    p.append(f'<text x="24" y="348" font-size="12" fill="{MUTED}" {font}>MUST: root .ssd; MAY: resources/</text>')
    # system structure
    p.append(f'<text x="326" y="82" font-size="13" font-weight="700" fill="{MUTED}" {font}>SystemStructure.ssd (System root)</text>')
    bx, bw = 326, 296
    p.append(f'<rect x="{bx}" y="94" width="{bw}" height="92" fill="#f1f5f9" stroke="{BLUE}" stroke-width="2"/>')
    p.append(f'<text x="{bx + 10}" y="116" font-size="13" font-weight="700" fill="{INK}" {font}>Component first</text>')
    p.append(f'<text x="{bx + 10}" y="134" font-size="11" fill="{RED}" {font}>source = resources/Feedthrough.fmu</text>')
    p.append(f'<text x="{bx + 10}" y="152" font-size="11" fill="{TEAL}" {font}>binding: parameters.ssv, mapping.ssm</text>')
    p.append(f'<text x="{bx + 10}" y="170" font-size="11" fill="{TEAL}" {font}>gainSetting=2.0 -&gt; Float64_fixed_parameter</text>')
    p.append(f'<rect x="{bx}" y="186" width="{bw}" height="24" fill="{BLUE}"/>')
    p.append(f'<text x="{bx + 10}" y="202" font-size="12" fill="#ffffff" {font}>out  Float64_continuous_output</text>')
    p.append(f'<line x1="{bx + 148}" y1="210" x2="{bx + 148}" y2="262" stroke="{INK}" stroke-width="2.5"/>')
    p.append(f'<path d="M {bx + 142} 254 L {bx + 148} 264 L {bx + 154} 254 Z" fill="{INK}"/>')
    p.append(f'<text x="{bx + 160}" y="240" font-size="12" font-weight="700" fill="{INK}" {font}>Connection</text>')
    p.append(f'<rect x="{bx}" y="264" width="{bw}" height="24" fill="{BLUE}"/>')
    p.append(f'<text x="{bx + 10}" y="280" font-size="12" fill="#ffffff" {font}>in   Float64_continuous_input</text>')
    p.append(f'<rect x="{bx}" y="288" width="{bw}" height="60" fill="#f1f5f9" stroke="{BLUE}" stroke-width="2"/>')
    p.append(f'<text x="{bx + 10}" y="310" font-size="13" font-weight="700" fill="{INK}" {font}>Component second</text>')
    p.append(f'<text x="{bx + 10}" y="328" font-size="11" fill="{RED}" {font}>source = resources/Feedthrough.fmu</text>')
    # counts and checks
    p.append(f'<line x1="16" y1="366" x2="{W - 16}" y2="366" stroke="{GRID}" stroke-width="1"/>')
    p.append(f'<text x="24" y="388" font-size="12" fill="{INK}" {font}>counted in the SSD: System {counts["System"]}, Component {counts["Component"]}, '
             f'Connector {counts["Connector"]}, Connection {counts["Connection"]}, ParameterBinding {counts["ParameterBinding"]}</text>')
    p.append(f'<text x="24" y="408" font-size="12" fill="{MUTED}" {font}>validate() makes {n_checks} checks on the archive; none of them runs the system</text>')
    p.append('</svg>')
    svgplot.Path(path).write_bytes(('\n'.join(p) + '\n').encode('utf-8'))


def CLAIMS(values):
    v = values
    return [
        v['n_entries'], v['n_component'], v['n_connector'], v['n_connection'], v['n_binding'], v['n_checks'],
        v['b_ssd'], v['b_ssv'], v['b_ssm'],
        f'build_ssp.py:{v["l_files"]}', f'build_ssp.py:{v["l_entries"]}', f'build_ssp.py:{v["l_unit"]}',
        f'build_ssp.py:{v["l_mismatch"]}', f'build_ssp.py:{v["l_two"]}', f'build_ssp.py:{v["l_xsd"]}',
        f'SystemStructure.ssd:{v["l_ssd_first"]}', f'SystemStructure.ssd:{v["l_ssd_connection"]}',
    ]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
