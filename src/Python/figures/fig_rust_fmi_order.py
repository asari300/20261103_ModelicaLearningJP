#!/usr/bin/env python3
"""Chapter 23: read the Rust FMI 2 caller as text and draw the order of acquire and release (stdlib only).

The input is the real file src/Rust/fmi-feedthrough/src/bin/fmi2-feedthrough.rs, the mock FMU written inside
src/Rust/fmi-feedthrough/tests/fmi_reference.rs and the C logger src/Rust/fmi-feedthrough/src/fmi_callbacks.c.
Nothing is compiled or run here: no cargo, no C compiler, no FMU, no shared library is loaded.  The module reads the
three files as text with regular expressions, finds the line of every FMI call, checks that the calls are in the FMI 2
order and that the two owners (Library, Instance) are declared in the order that makes Rust drop them in reverse, counts
the unsafe sites and the declared C functions, and draws one SVG:

    ownership_order.svg   acquire and release events in source order, with the life of Library and Instance as bars

What the repository ran is a CI record (the rust job), copied into RECORDED.  The mock FMU in the test names the same 9
FMI functions that the caller looks up, which is checked here as well.
"""
import csv
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import svgplot

TOPIC = 'rust-fmi-order'
CHAPTERS = ('book/chapters/23-rust.md', 'book/exercises/23-rust.md')
# copied from CI records; the strings must appear in the record file
RECORDED = (
    ('t=1 output=2', 'doc/reports/STATUS.md', 'S009 (local run)'),
    ('test frees_instance_after_setup_error ... ok', 'log/work/2026-12-02-s085-book-p13-ch23.md', 'run 46887221268'),
    ('test rejects_nan_from_successful_mock_fmu ... ok', 'log/work/2026-12-02-s085-book-p13-ch23.md', 'run 46887221268'),
    ('test reference_feedthrough_at_communication_points ... ok', 'log/work/2026-12-02-s085-book-p13-ch23.md', 'run 46887221268'),
)

ROOT = svgplot.ROOT
SRC = ROOT / 'src/Rust/fmi-feedthrough/src/bin/fmi2-feedthrough.rs'
CALLBACKS = ROOT / 'src/Rust/fmi-feedthrough/src/fmi_callbacks.c'
TEST = ROOT / 'src/Rust/fmi-feedthrough/tests/fmi_reference.rs'

# (event, kind, regex that finds its first source line).  kind: ffi = a call into C, rust = an owner is made.
EVENTS = (
    ('dlopen', 'ffi', r'unsafe \{ dlopen\('),
    ('Library(raw)', 'rust', r'let lib=Library\(raw\)'),
    ('dlsym x9 (sym!)', 'ffi', r'let instantiate=sym!\('),
    ('fmi2Instantiate', 'ffi', r'unsafe \{ instantiate\('),
    ('Instance { c, free }', 'rust', r'let instance=Instance'),
    ('fmi2SetupExperiment', 'ffi', r'setup\(c,0,'),
    ('fmi2EnterInitializationMode', 'ffi', r'enter\(c\)'),
    ('fmi2ExitInitializationMode', 'ffi', r'exit\(c\)\)\?'),
    ('fmi2SetReal', 'ffi', r'set\(c,&7'),
    ('fmi2DoStep', 'ffi', r'step\(c,0\.0'),
    ('fmi2GetReal', 'ffi', r'get\(c,&8'),
    ('fmi2Terminate', 'ffi', r'terminate\(c\)\)\?'),
    ('drop(instance) = fmi2FreeInstance', 'ffi', r'drop\(instance\)'),
    ('drop(lib) = dlclose', 'ffi', r'drop\(lib\)'),
)
# the FMI 2 functions of the Co-Simulation slave this caller looks up, in the order of the lookups
FMI_FUNCTIONS = (
    'fmi2Instantiate', 'fmi2FreeInstance', 'fmi2SetupExperiment', 'fmi2EnterInitializationMode',
    'fmi2ExitInitializationMode', 'fmi2SetReal', 'fmi2GetReal', 'fmi2DoStep', 'fmi2Terminate',
)
LIBC = ('dlopen', 'dlsym', 'dlclose', 'dlerror', 'fmi_logger', 'calloc', 'free')
IN_UNSAFE_BLOCK = (44, 52)      # `unsafe {` ... `}` around the calls of the experiment
W, ROW, TOP = 640, 30, 98


def read():
    return SRC.read_text(encoding='utf-8')


def line_of(text, pattern):
    m = re.search(pattern, text)
    if not m:
        raise AssertionError(f'{SRC.name}: {pattern!r} not found')
    return text.count('\n', 0, m.start()) + 1, m.start()


def analyse(text):
    lines = text.splitlines()
    rows, offsets = [], []
    for name, kind, pattern in EVENTS:
        line, off = line_of(text, pattern)
        rows.append({'event': name, 'kind': kind, 'line': line})
        offsets.append(off)
    # 1. the calls are in the FMI 2 order: instantiate, setup, enter, exit, set, doStep, get, terminate, free
    if offsets != sorted(offsets):
        raise AssertionError('the events are not in source order')
    # 2. the nine symbols that dlsym looks up are the nine FMI functions, in this order
    looked_up = re.findall(r'sym!\("(\w+)"', text)
    if tuple(looked_up) != FMI_FUNCTIONS:
        raise AssertionError(f'looked-up symbols differ: {looked_up}')
    # 3. the mock FMU of the test defines exactly these nine functions
    mock = set(re.findall(r'(?:void \*|int |void )(fmi2\w+)\(', TEST.read_text(encoding='utf-8')))
    if mock != set(FMI_FUNCTIONS):
        raise AssertionError(f'the mock FMU defines {sorted(mock)}')
    # 4. the owners: a Drop that calls dlclose, a Drop that calls the looked-up fmi2FreeInstance
    drop_lib = re.search(r'impl Drop for Library \{[^\n]*dlclose\(self\.0\)', text)
    drop_inst = re.search(r'impl Drop for Instance \{[^\n]*\(self\.free\)\(self\.c\)', text)
    if not (drop_lib and drop_inst):
        raise AssertionError('Drop of Library or Instance changed')
    line_drop_lib = text.count('\n', 0, drop_lib.start()) + 1
    line_drop_inst = text.count('\n', 0, drop_inst.start()) + 1
    # 5. reverse of declaration: lib is declared before instance, and the explicit drops release instance first
    by = {r['event']: r for r in rows}
    if not by['Library(raw)']['line'] < by['Instance { c, free }']['line']:
        raise AssertionError('lib must be declared before instance')
    if not by['drop(instance) = fmi2FreeInstance']['line'] == by['drop(lib) = dlclose']['line']:
        raise AssertionError('the two drops are expected on one line')
    if text.index('drop(instance)') > text.index('drop(lib)'):
        raise AssertionError('instance must be released before lib')
    # 6. every FFI call sits in an unsafe block: the dlopen and instantiate lines carry their own, the others are inside 44-52
    first, last = IN_UNSAFE_BLOCK
    if 'unsafe {' not in lines[first - 1] or lines[last - 1].strip() != '}':
        raise AssertionError('the unsafe block of the experiment moved')
    for r in rows:
        if r['kind'] == 'ffi' and r['event'].startswith('fmi2') and r['event'] != 'fmi2Instantiate':
            if not first <= r['line'] <= last:
                raise AssertionError(f"{r['event']} is outside the unsafe block")
    # 7. terminate is called only when every status was OK: on the success path after the output check, and before the
    # return of a failed output check (statuses OK); never on a `?` path (FMI 2.0.5: no fmi2Terminate after Error or Fatal)
    wrong = text.index('wrong output')
    if text.count('terminate(c)') != 2 or not text.index('terminate(c)') < wrong < text.rindex('terminate(c)'):
        raise AssertionError('terminate must be called before the failed output check returns, and once after the check')
    # 7b. after fmi2Fatal (status 4) the Instance does not call fmi2FreeInstance
    if 'FATAL.store(true' not in text or not re.search(r'impl Drop for Instance \{[^\n]*if !FATAL\.load', text):
        raise AssertionError('the Fatal flag no longer stops fmi2FreeInstance')
    # 8. status(): 0 (OK) and 1 (warning) pass, anything else is an Err
    if not re.search(r'fn status\(.*?if s<=1 && s>=0', text):
        raise AssertionError('status() changed')
    # 9. exits after the Instance exists: the `?` and the return Err between its creation and the drops
    inst, drops = by['Instance { c, free }']['line'], by['drop(instance) = fmi2FreeInstance']['line']
    body = lines[inst: drops - 1]
    exits_q = sum(l.count(')?') for l in body)
    exits_return = sum(l.count('return Err') for l in body)
    return rows, {
        'looked_up': len(looked_up), 'line_drop_lib': line_drop_lib, 'line_drop_inst': line_drop_inst,
        'exits_q': exits_q, 'exits_return': exits_return,
    }


def count_unsafe(text):
    externs = [name for body in re.findall(r'extern "C" \{([^}]*)\}', text) for name in re.findall(r'\bfn (\w+)', body)]
    if tuple(externs) != LIBC:
        raise AssertionError(f'extern functions differ: {externs}')
    return {
        'unsafe_blocks': len(re.findall(r'unsafe\s*\{', text)),
        'unsafe_fn': len(re.findall(r'unsafe\s+fn\b', text)),
        'unsafe_fn_types': len(re.findall(r'unsafe\s+extern\s+"C"\s+fn', text)),
        'transmute': text.count('transmute::'),
        'extern_decls': len(externs),
        'extern_blocks': len(re.findall(r'(?m)^(?:#\[link[^\n]*\n)?extern "C" \{', text)),
        'repr_c': text.count('#[repr(C)]'),
        'drop_impls': len(re.findall(r'impl Drop for', text)),
    }


def unsafe_rows(text):
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for kind, pattern in (('block', r'unsafe\s*\{'), ('fn', r'unsafe\s+fn\b'), ('fn_type', r'unsafe\s+extern\s+"C"\s+fn')):
            n = len(re.findall(pattern, line))
            if n:
                out.append((i, kind, n))
    return out


def ownership_svg(path, rows, meta):
    height = TOP + ROW * len(rows) + 62
    xl, xk, xn, xu, xb1, xb2 = 24, 318, 408, 478, 540, 590
    first_lib = next(i for i, r in enumerate(rows) if r['event'] == 'Library(raw)')
    first_inst = next(i for i, r in enumerate(rows) if r['event'] == 'Instance { c, free }')
    end_inst = next(i for i, r in enumerate(rows) if r['event'].startswith('drop(instance)'))
    end_lib = next(i for i, r in enumerate(rows) if r['event'].startswith('drop(lib)'))
    ys = [TOP + ROW * i for i in range(len(rows))]
    font = svgplot.FONT
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img">',
        '<title>Order of acquire and release in the Rust FMI 2 caller</title>',
        f'<desc>The {len(rows)} events of fmi2-feedthrough.rs in source order, from dlopen to dlclose. The Library bar starts when the '
        'handle is wrapped and ends at its release; the Instance bar starts when the instance is wrapped and ends first, so the '
        'release order is the reverse of the acquire order: fmi2FreeInstance before dlclose.</desc>',
        f'<rect x="0" y="0" width="{W}" height="{height}" fill="#ffffff"/>',
        f'<text x="{xl}" y="28" font-size="15" font-weight="700" fill="#162236" {font}>fmi2-feedthrough.rs: acquire in order, release in reverse</text>',
        f'<text x="{xl}" y="48" font-size="12" fill="#33475b" {font}>{len(rows)} events in source order; line numbers are read from the file; U = inside an unsafe block</text>',
        f'<text x="{xk}" y="{TOP - 30}" font-size="12" font-weight="700" fill="#33475b" {font}>kind</text>',
        f'<text x="{xn}" y="{TOP - 30}" font-size="12" font-weight="700" fill="#33475b" {font}>line</text>',
        f'<text x="{xu - 6}" y="{TOP - 30}" font-size="12" font-weight="700" fill="#33475b" {font}>U</text>',
        f'<text x="{xb1 - 18}" y="{TOP - 30}" font-size="12" font-weight="700" fill="#1f6fb2" {font}>Library</text>',
        f'<text x="{xb2 - 14}" y="{TOP - 30}" font-size="12" font-weight="700" fill="#c1121f" {font}>Instance</text>',
    ]
    # bars first, so that text stays on top
    for x, a, b, color, dash in ((xb1 + 12, first_lib, end_lib, '#1f6fb2', ''), (xb2 + 12, first_inst, end_inst, '#c1121f', '7 4')):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        p.append(f'<line x1="{x}" y1="{ys[a] - 4}" x2="{x}" y2="{ys[b] - 4}" stroke="{color}" stroke-width="5"{d}/>')
        p.append(f'<circle cx="{x}" cy="{ys[a] - 4}" r="6" fill="{color}"/>')
        p.append(f'<rect x="{x - 6}" y="{ys[b] - 10}" width="12" height="12" fill="#ffffff" stroke="{color}" stroke-width="2.5"/>')
    p.append(f'<text x="{xb2 + 26}" y="{ys[end_inst] - 0}" font-size="12" font-weight="700" fill="#c1121f" {font}>1</text>')
    p.append(f'<text x="{xb1 + 26}" y="{ys[end_lib] - 0}" font-size="12" font-weight="700" fill="#1f6fb2" {font}>2</text>')
    for i, r in enumerate(rows):
        y = ys[i]
        shade = '#f1f5f9' if r['kind'] == 'rust' else '#ffffff'
        p.append(f'<rect x="{xl - 8}" y="{y - 19}" width="{xb1 - xl - 6}" height="{ROW - 2}" fill="{shade}" stroke="#d4dbe4" stroke-width="1"/>')
        p.append(f'<text x="{xl}" y="{y}" font-size="13" fill="#162236" {font}>{i + 1}. {escape(r["event"])}</text>')
        p.append(f'<text x="{xk}" y="{y}" font-size="12" fill="#33475b" {font}>{"FFI call" if r["kind"] == "ffi" else "owner made"}</text>')
        p.append(f'<text x="{xn}" y="{y}" font-size="12" fill="#33475b" {font}>{escape(r["lines"])}</text>')
        if r['unsafe']:
            p.append(f'<text x="{xu - 6}" y="{y}" font-size="12" font-weight="700" fill="#c1121f" {font}>U</text>')
    yb = ys[-1] + 34
    p.append(f'<text x="{xl}" y="{yb}" font-size="12" fill="#33475b" {font}>filled dot = owner made, hollow square = Drop runs; solid blue = Library, dashed red = Instance</text>')
    p.append(f'<text x="{xl}" y="{yb + 18}" font-size="12" fill="#33475b" {font}>an early return (? or return Err) after row 5 drops Instance (1), then Library (2); no terminate on error</text>')
    p.append('</svg>')
    svgplot.Path(path).write_bytes(('\n'.join(p) + '\n').encode('utf-8'))


def build(out_dir):
    out_dir = Path(out_dir)
    text = read()
    rows, meta = analyse(text)
    counts = count_unsafe(text)
    callbacks = CALLBACKS.read_text(encoding='utf-8')
    if 'va_start' not in callbacks or 'vfprintf' not in callbacks:
        raise AssertionError('the C logger no longer handles the variadic arguments')
    lines_by_event = {'dlsym x9 (sym!)': '34-36'}
    for r in rows:
        r['lines'] = lines_by_event.get(r['event'], str(r['line']))
        r['unsafe'] = r['kind'] == 'ffi'
    # the C logger and the callbacks struct are what the FMU calls back: not part of the order
    with (out_dir / 'rust_fmi_order.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('seq', 'event', 'kind', 'source_line', 'unsafe'))
        for i, r in enumerate(rows, 1):
            w.writerow((i, r['event'], r['kind'], r['lines'], 'U' if r['unsafe'] else ''))
    with (out_dir / 'unsafe_sites.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('source_line', 'kind', 'count'))
        w.writerows(unsafe_rows(text))
    ownership_svg(out_dir / 'ownership_order.svg', rows, meta)
    by = {r['event']: r['line'] for r in rows}
    n_lines = len(text.splitlines())
    return {
        'n_lines': str(n_lines), 'c_lines': str(len(callbacks.splitlines())),
        'n_fmi': str(len(FMI_FUNCTIONS)), 'n_extern': str(counts['extern_decls']),
        'n_blocks': str(counts['unsafe_blocks']), 'n_unsafe_fn': str(counts['unsafe_fn']),
        'n_transmute': str(counts['transmute']), 'n_repr_c': str(counts['repr_c']), 'n_drop': str(counts['drop_impls']),
        'n_events': str(len(rows)),
        'exits_q': str(meta['exits_q']), 'exits_return': str(meta['exits_return']),
        'exits': str(meta['exits_q'] + meta['exits_return']),
        'l_dlopen': str(by['dlopen']), 'l_lib': str(by['Library(raw)']), 'l_inst': str(by['Instance { c, free }']),
        'l_instantiate': str(by['fmi2Instantiate']), 'l_setup': str(by['fmi2SetupExperiment']),
        'l_set': str(by['fmi2SetReal']), 'l_step': str(by['fmi2DoStep']), 'l_get': str(by['fmi2GetReal']),
        'l_terminate': str(by['fmi2Terminate']), 'l_drops': str(by['drop(lib) = dlclose']),
        'l_drop_lib': str(meta['line_drop_lib']), 'l_drop_inst': str(meta['line_drop_inst']),
        'l_exp_block': str(IN_UNSAFE_BLOCK[0]), 'l_dlerror': str(line_of(text, r'let e=dlerror\(\)')[0]),
        'l_tol': str(line_of(text, r'1e-12')[0]),
    }


def CLAIMS(values):
    v = values
    cite = lambda key: f'fmi2-feedthrough.rs:{v[key]}'
    return [
        v['n_lines'], v['c_lines'], v['n_fmi'], v['n_extern'], v['n_blocks'], v['exits_q'], v['exits'],
        cite('l_dlopen'), cite('l_lib'), cite('l_inst'), cite('l_instantiate'), cite('l_terminate'), cite('l_drops'),
        cite('l_drop_lib'), cite('l_drop_inst'), cite('l_dlerror'), cite('l_tol'),
    ]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
