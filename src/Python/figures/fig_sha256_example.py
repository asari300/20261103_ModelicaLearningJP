#!/usr/bin/env python3
"""Chapter 35: what a SHA-256 match says and does not say, with two small examples and the pins of this repository (stdlib only).

Example 1 hashes a 15-byte string and the same string with its last byte changed by one bit, and counts the differing
bits of the two 256-bit digests (also for all 120 one-bit changes).  Example 2 builds the same one-file ZIP twice in memory
(stored, fixed fields) with two modification times 2 s apart: the member bytes and their SHA-256 are equal, the ZIP bytes
and their SHA-256 are not.  A third check writes a small file to a temporary folder, zips it with ZipFile.write twice with
the same modification time and once with another: only the changed time changes the bytes (build_ssp.py used to write
its .ssp this way; since S105 it fixes the time with ZipInfo, so the same inputs give the same bytes).  Nothing is fetched, no FMU is opened, no .zip is written to the repository.

The pins are read from the real files as text: the three SHA-256 values of scripts/fetch_reference_fmu.py, the checksums of
mise.lock and the fingerprints and `uses:` lines of .github/workflows/ci.yml.  Only properties that rarely change are
counted (no job or step counts, no manifest size).  CI facts are copied into RECORDED.
"""
import csv
import hashlib
import io
import os
import re
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import svgplot

TOPIC = 'sha256-example'
CHAPTERS = ('book/chapters/35-fmu-distribution.md', 'book/exercises/35-fmu-distribution.md')
RECORDED = (
    ('verified hashes and extracted Reference FMU and SSP schemas', 'log/work/2026-12-02-s087-book-p13-ch24.md', 'run 46887221268'),
)

ROOT = svgplot.ROOT
FETCH = ROOT / 'scripts/fetch_reference_fmu.py'
LOCK = ROOT / 'mise.lock'
CI = ROOT / '.github/workflows/ci.yml'
BUILD_SSP = ROOT / 'src/Python/ssp/build_ssp.py'

MESSAGE = b'Feedthrough.fmu'
CHANGED = b'Feedthrough.fmt'      # last byte 0x75 -> 0x74: one bit
MEMBER_NAME = 'modelDescription.xml'
MEMBER = b'<fmiModelDescription fmiVersion="2.0"/>\n'
TIME_A, TIME_B = (2000, 1, 1, 0, 0, 0), (2000, 1, 1, 0, 0, 2)   # a DOS time counts in 2-second steps
W, H = 640, 390
INK, MUTED, GRID = '#162236', '#33475b', '#d4dbe4'
BLUE, RED = '#1f6fb2', '#c1121f'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def differing_bits(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count('1')


def make_zip(date_time):
    """One stored member with every header field fixed, so that only the time can differ (and the bytes agree on any Python)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        info = zipfile.ZipInfo(MEMBER_NAME, date_time=date_time)
        info.compress_type = zipfile.ZIP_STORED
        info.create_system = 3
        info.external_attr = 0o644 << 16
        z.writestr(info, MEMBER)
    return buf.getvalue()


def zip_of_file_with_mtime(mtime):
    """ZipFile.write takes the modification time from the file (build_ssp.py no longer relies on this)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'a.txt'
        path.write_bytes(b'same content\n')
        os.utime(path, (mtime, mtime))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            z.write(path, 'a.txt')
        return sha(buf.getvalue())


def read_pins():
    fetch = FETCH.read_text(encoding='utf-8')
    digests = re.findall(r"'([0-9a-f]{64})'", fetch)
    if len(digests) != 3:
        raise AssertionError(f'fetch_reference_fmu.py should pin 3 SHA-256 values: {len(digests)}')
    if 'hashlib.sha256(data).hexdigest()' not in fetch or 'SHA-256 mismatch' not in fetch:
        raise AssertionError('fetch_reference_fmu.py no longer compares SHA-256')
    lines = fetch.splitlines()
    l_fmu = next(i for i, t in enumerate(lines, 1) if t.startswith('FMU_HASH ='))
    l_mismatch = next(i for i, t in enumerate(lines, 1) if 'SHA-256 mismatch' in t)
    l_first = next(i for i, t in enumerate(lines, 1) if re.search(r"'[0-9a-f]{64}'", t))     # S099: the three expected values sit on l_first..l_fmu
    lock = LOCK.read_text(encoding='utf-8')
    names, with_sum, n_sum, tool = [], set(), 0, None
    for line in lock.splitlines():
        m = re.match(r'\[\[tools\.(\w+)\]\]', line)
        if m:
            tool = m.group(1)
            if tool not in names:
                names.append(tool)
        if re.match(r'checksum = "sha256:[0-9a-f]{64}"', line):
            n_sum += 1
            with_sum.add(tool)
    ci = CI.read_text(encoding='utf-8')
    m = re.search(r'^  OPENMODELICA_KEY_FPRS: "([0-9A-F ]+)"$', ci, re.M)
    fprs = m.group(1).split()
    uses = re.findall(r'^\s*(?:- )?uses: (\S+)$', ci, re.M)
    if not uses or any(re.search(r'@[0-9a-f]{40}$', u) for u in uses) or not all(re.search(r'@v\d+$', u) for u in uses):
        raise AssertionError('the actions are no longer all pinned by a major tag')
    if 'sha256sum -c -' not in ci or 'test "$got" = "$OPENMODELICA_KEY_FPRS"' not in ci:
        raise AssertionError('CI no longer checks a SHA-256 or the apt key fingerprints')
    if len(digests) != 3 or [len(f) for f in fprs] != [40, 40]:
        raise AssertionError('pins changed')
    zip_line = next(i for i, t in enumerate(BUILD_SSP.read_text(encoding='utf-8').splitlines(), 1) if 'z.writestr(zipfile.ZipInfo(' in t and '(1980, 1, 1, 0, 0, 0)' in t)
    return {
        'digests': digests, 'l_fmu_hash': l_fmu, 'l_mismatch': l_mismatch, 'l_first': l_first,
        'lock_tools': [n for n in names if n in with_sum], 'lock_without': [n for n in names if n not in with_sum],
        'n_lock_checksums': n_sum, 'fprs': fprs, 'l_zip_write': zip_line,
    }


def build(out_dir):
    out_dir = Path(out_dir)
    # example 1: one byte, one bit
    h_msg, h_chg = sha(MESSAGE), sha(CHANGED)
    n_diff = differing_bits(h_msg, h_chg)
    if len(MESSAGE) != 15 or len(h_msg) != 64 or MESSAGE[-1] ^ CHANGED[-1] != 1 or MESSAGE[:-1] != CHANGED[:-1]:
        raise AssertionError('example 1 inputs changed')
    flips = []
    for i in range(len(MESSAGE) * 8):
        data = bytearray(MESSAGE)
        data[i // 8] ^= 1 << (i % 8)
        flips.append(differing_bits(h_msg, sha(bytes(data))))
    # example 2: same member, two containers
    za, zb = make_zip(TIME_A), make_zip(TIME_B)
    with zipfile.ZipFile(io.BytesIO(za)) as a, zipfile.ZipFile(io.BytesIO(zb)) as b:
        member_a, member_b = a.read(MEMBER_NAME), b.read(MEMBER_NAME)
        times = (a.getinfo(MEMBER_NAME).date_time, b.getinfo(MEMBER_NAME).date_time)
    if member_a != member_b or sha(member_a) != sha(member_b) or sha(za) == sha(zb) or len(za) != len(zb) or times != (TIME_A, TIME_B):
        raise AssertionError('example 2 is not what the chapter says')
    positions = [i for i in range(len(za)) if za[i] != zb[i]]
    if len(positions) != 2:
        raise AssertionError(f'the two ZIPs should differ in 2 bytes: {positions}')
    # plain ZipFile.write: the file's own time goes into the ZIP (build_ssp.py fixes the time instead)
    same_a, same_b = zip_of_file_with_mtime(1700000000), zip_of_file_with_mtime(1700000000)
    other = zip_of_file_with_mtime(1700000100)
    if same_a != same_b or same_a == other:
        raise AssertionError('ZipFile.write no longer depends only on the file time')
    pins = read_pins()
    if (len(pins['lock_tools']), pins['lock_without'], pins['n_lock_checksums']) != (8, ['rust'], 56):
        raise AssertionError(f'mise.lock changed: {pins["lock_tools"]} {pins["lock_without"]} {pins["n_lock_checksums"]}')

    with (out_dir / 'bit_flip.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('input', 'bytes', 'sha256', 'differing_bits_of_256'))
        w.writerow((MESSAGE.decode(), len(MESSAGE), h_msg, 0))
        w.writerow((CHANGED.decode(), len(CHANGED), h_chg, n_diff))
        w.writerow(('all 120 one-bit changes: min', '', '', min(flips)))
        w.writerow(('all 120 one-bit changes: max', '', '', max(flips)))
        w.writerow(('all 120 one-bit changes: mean', '', '', f'{sum(flips) / len(flips):.1f}'))
    with (out_dir / 'container.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('zip', 'modified_time', 'zip_bytes', 'zip_sha256', 'member_sha256'))
        w.writerow(('A', '2000-01-01 00:00:00', len(za), sha(za), sha(member_a)))
        w.writerow(('B', '2000-01-01 00:00:02', len(zb), sha(zb), sha(member_b)))
        w.writerow(('differing byte positions', ' '.join(map(str, positions)), '', '', ''))
    release, ssp, fmu = pins['digests']
    fp_new, fp_old = pins['fprs']
    rows = (
        ('Reference FMUs v0.0.42 ZIP', 'SHA-256', release, 'compared at every fetch (hashlib)', 'scripts/fetch_reference_fmu.py'),
        ('SSP 2.0 standard ZIP', 'SHA-256', ssp, 'compared at every fetch (hashlib)', 'scripts/fetch_reference_fmu.py'),
        ('Feedthrough.fmu inside the first ZIP', 'SHA-256', fmu, 'compared after the ZIP matched', 'scripts/fetch_reference_fmu.py'),
        ('tools (mise)', f'{pins["n_lock_checksums"]} checksums for {len(pins["lock_tools"])} tools; {", ".join(pins["lock_without"])} has none', '', 'mise install --locked', 'mise.lock'),
        ('apt key of OpenModelica', 'primary key fingerprints', f'{fp_new} {fp_old}', 'compared with gpg --show-keys', '.github/workflows/ci.yml'),
        ('GitHub Actions', 'major tags (@v7 and so on), none by commit SHA', '', 'resolved by GitHub at each run', '.github/workflows/ci.yml'),
        ('transfer manifest', 'SHA-256 and size of the tracked files', '', 'scripts/handoff.py verify', 'handoff/manifest.json'),
    )
    with (out_dir / 'pins.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('target', 'what is fixed', 'value', 'checked by', 'where'))
        w.writerows(rows)
    figure(out_dir / 'sha256_example.svg', h_msg, h_chg, n_diff, za, zb, member_a, positions)
    return {
        'h_msg8': h_msg[:8], 'h_chg8': h_chg[:8], 'n_diff': str(n_diff), 'n_bits': '256', 'n_bytes': str(len(MESSAGE)),
        'n_flips': str(len(flips)), 'flip_min': str(min(flips)), 'flip_max': str(max(flips)),
        'flip_mean': f'{sum(flips) / len(flips):.1f}',
        'zip_len': str(len(za)), 'zip_diff': str(len(positions)),
        'zip_a8': sha(za)[:8], 'zip_b8': sha(zb)[:8], 'member8': sha(member_a)[:8],
        'h_release8': release[:8], 'h_ssp8': ssp[:8], 'h_fmu8': fmu[:8],
        'fp_new8': fp_new[:8], 'fp_old8': fp_old[:8],
        'n_lock_checksums': str(pins['n_lock_checksums']), 'n_lock_tools': str(len(pins['lock_tools'])),
        'l_first': str(pins['l_first']), 'l_fmu_hash': str(pins['l_fmu_hash']), 'l_mismatch': str(pins['l_mismatch']), 'l_zip_write': str(pins['l_zip_write']),
    }


def figure(path, h_msg, h_chg, n_diff, za, zb, member, positions):
    font = svgplot.FONT
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">',
        '<title>SHA-256: one changed byte, and the same content in two ZIP containers</title>',
        '<desc>Left, a 16 by 16 grid of the 256 bits of a SHA-256 digest: the filled cells are the 139 bits that differ when the '
        'last byte of a 15-byte string changes by one bit. Right, two ZIP files that hold the same member and differ only in the '
        'stored modification time: the member digests are equal, the ZIP digests are not, and 2 of the 178 bytes differ.</desc>',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="24" y="28" font-size="15" font-weight="700" fill="{INK}" {font}>SHA-256: equal bytes give equal digests, nothing else</text>',
        f'<text x="24" y="48" font-size="12" fill="{MUTED}" {font}>computed with hashlib and zipfile; no file is fetched and no FMU is opened</text>',
        f'<text x="24" y="82" font-size="13" font-weight="700" fill="{INK}" {font}>1 byte changed: {n_diff} of 256 bits differ</text>',
    ]
    x0, y0, c = 24, 94, 14
    xor = int(h_msg, 16) ^ int(h_chg, 16)
    for i in range(256):
        on = (xor >> (255 - i)) & 1
        x, y = x0 + (i % 16) * c, y0 + (i // 16) * c
        fill = f'fill="{BLUE}"' if on else 'fill="#ffffff"'
        p.append(f'<rect x="{x}" y="{y}" width="{c}" height="{c}" {fill} stroke="{GRID}" stroke-width="1"/>')
    p.append(f'<text x="{x0}" y="{y0 + 16 * c + 18}" font-size="12" fill="{INK}" {font}>Feedthrough.fmu  {h_msg[:8]}...</text>')
    p.append(f'<text x="{x0}" y="{y0 + 16 * c + 34}" font-size="12" fill="{INK}" {font}>Feedthrough.fmt  {h_chg[:8]}...</text>')
    p.append(f'<text x="{x0}" y="{y0 + 16 * c + 50}" font-size="11" fill="{MUTED}" {font}>filled cell = bit that differs (u 0x75, t 0x74)</text>')
    bx, bw = 326, 290
    p.append(f'<text x="{bx}" y="82" font-size="13" font-weight="700" fill="{INK}" {font}>same content, two containers</text>')
    for k, (name, data, t, color, dash) in enumerate((('ZIP A', za, '00:00:00', BLUE, ''), ('ZIP B', zb, '00:00:02', RED, '6 3'))):
        y = 94 + k * 92
        d = f' stroke-dasharray="{dash}"' if dash else ''
        p.append(f'<rect x="{bx}" y="{y}" width="{bw}" height="80" fill="#ffffff" stroke="{color}" stroke-width="2"{d}/>')
        p.append(f'<text x="{bx + 10}" y="{y + 20}" font-size="13" font-weight="700" fill="{INK}" {font}>{name}: modified {t}</text>')
        p.append(f'<text x="{bx + 10}" y="{y + 40}" font-size="12" fill="{INK}" {font}>member sha256  {sha(member)[:8]}...</text>')
        p.append(f'<text x="{bx + 10}" y="{y + 60}" font-size="12" fill="{INK}" {font}>zip sha256     {sha(data)[:8]}...</text>')
    p.append(f'<text x="{bx}" y="298" font-size="12" fill="{INK}" {font}>member: equal. zip: {escape("not equal")}.</text>')
    p.append(f'<text x="{bx}" y="316" font-size="11" fill="{MUTED}" {font}>{len(positions)} of {len(za)} bytes differ (the time fields)</text>')
    p.append('</svg>')
    svgplot.Path(path).write_bytes(('\n'.join(p) + '\n').encode('utf-8'))


def CLAIMS(values):
    v = values
    return [
        v['n_diff'], v['n_bits'], v['flip_min'], v['flip_max'], v['flip_mean'], v['h_msg8'], v['h_chg8'],
        v['zip_len'], v['zip_a8'], v['zip_b8'], v['member8'],
        v['h_release8'], v['h_fmu8'], v['n_lock_checksums'], v['n_lock_tools'],
        v['fp_new8'], v['fp_old8'],
        f'fetch_reference_fmu.py:{v["l_first"]}`〜`:{v["l_fmu_hash"]}', f'fetch_reference_fmu.py:{v["l_fmu_hash"]}', f'fetch_reference_fmu.py:{v["l_mismatch"]}', f'build_ssp.py:{v["l_zip_write"]}',
    ]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
