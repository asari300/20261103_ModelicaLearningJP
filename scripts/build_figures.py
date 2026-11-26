#!/usr/bin/env python3
"""Build every figure module, or check that data/ matches a fresh build.

A figure module lives at src/Python/figures/fig_<topic>.py and defines:

    TOPIC     folder name under data/
    CHAPTERS  chapter and exercise files whose text must contain CLAIMS
    build(out_dir) -> dict of values used by CLAIMS
    CLAIMS(values) -> list of strings that must appear in CHAPTERS
    RECORDED  optional [(string, path, run ID or session number)] copied from a CI record

    python3 scripts/build_figures.py          # write data/<topic>/
    python3 scripts/build_figures.py --check  # build in a temporary folder and compare bytes
"""
import argparse
import importlib.util
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / 'src/Python/figures'
MAX_BYTES = 40000
SVG = '{http://www.w3.org/2000/svg}'


def discover():
    return sorted(FIGURES.glob('fig_*.py'))


def load_module(path):
    if str(FIGURES) not in sys.path:
        sys.path.insert(0, str(FIGURES))
    spec = importlib.util.spec_from_file_location(path.stem.replace('-', '_'), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def contract_errors(module):
    errors = []
    topic = getattr(module, 'TOPIC', None)
    if not isinstance(topic, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', topic):
        errors.append('TOPIC must be a lower-case folder name')
    chapters = getattr(module, 'CHAPTERS', None)
    if not isinstance(chapters, (list, tuple)) or not chapters:
        errors.append('CHAPTERS must be a non-empty list')
    elif not all(isinstance(c, str) and c for c in chapters):
        errors.append('CHAPTERS entries must be non-empty strings')
    if not callable(getattr(module, 'build', None)):
        errors.append('build(out_dir) is missing')
    if not callable(getattr(module, 'CLAIMS', None)):
        errors.append('CLAIMS(values) is missing')
    recorded = getattr(module, 'RECORDED', [])
    if not isinstance(recorded, (list, tuple)):
        errors.append('RECORDED must be a list')
    else:
        for i, item in enumerate(recorded):
            if not (isinstance(item, (list, tuple)) and len(item) == 3 and all(isinstance(v, str) and v for v in item)):
                errors.append(f'RECORDED[{i}] must be (string, path, run id)')
    return errors


def build_module(module, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    values = module.build(out_dir)
    if values is None:
        values = {}
    if not isinstance(values, dict):
        raise TypeError('build(out_dir) must return a dict')
    return values


def contains_token(text, token):
    """True when token appears as a whole word, not inside 127.0.0.1 or 14.64."""
    pattern = r'(?<![0-9A-Za-z.+\-])' + re.escape(token) + r'(?![0-9A-Za-z.])'
    return re.search(pattern, text) is not None


def missing_claims(claims, texts):
    return [claim for claim in claims if not contains_token(texts, claim)]


def claim_errors(module, values):
    texts = ''
    errors = []
    for rel in module.CHAPTERS:
        path = ROOT / rel
        if not path.is_file():
            errors.append(f'{rel}: missing chapter or exercise file')
        else:
            texts += path.read_text(encoding='utf-8')
    for claim in missing_claims(module.CLAIMS(values), texts):
        errors.append(f'CLAIMS not found in CHAPTERS: {claim!r}')
    return errors


def recorded_errors(module):
    errors = []
    for string, rel, run in getattr(module, 'RECORDED', []):
        path = ROOT / rel
        if not path.is_file():
            errors.append(f'RECORDED {rel}: file is missing')
        elif not contains_token(path.read_text(encoding='utf-8'), string):
            errors.append(f'RECORDED {rel}: {string!r} (run {run}) is not in the record')
        elif not run.strip():
            errors.append(f'RECORDED {rel}: run id is empty')
    return errors


def svg_errors(path):
    errors = []
    data = path.read_bytes()
    if b'<script' in data.lower():
        errors.append(f'{path.name}: contains <script>')
    if len(data) > MAX_BYTES:
        errors.append(f'{path.name}: {len(data)} bytes exceeds {MAX_BYTES}')
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        return errors + [f'{path.name}: not valid XML ({exc})']
    if root.tag != SVG + 'svg':
        errors.append(f'{path.name}: root element is not svg')
    if not root.get('viewBox'):
        errors.append(f'{path.name}: missing viewBox')
    if root.get('role') != 'img':
        errors.append(f'{path.name}: missing role="img"')
    for tag in ('title', 'desc'):
        node = root.find(SVG + tag)
        if node is None or not (node.text or '').strip():
            errors.append(f'{path.name}: missing <{tag}>')
    return errors


def stale_files(produced_root, target):
    """Files under target that the fresh build did not produce, as relative names."""
    produced_root = Path(produced_root)
    target = Path(target)
    made = {p.relative_to(produced_root).as_posix() for p in produced_root.rglob('*') if p.is_file()}
    have = {p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()} if target.is_dir() else set()
    return sorted(have - made)


def check():
    modules = discover()
    errors = []
    if not modules:
        errors.append('no figure modules found')
    files = 0
    differences = 0
    for path in modules:
        module = load_module(path)
        module_errors = contract_errors(module)
        errors.extend(f'{path.name}: {error}' for error in module_errors)
        if module_errors:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'out'
            values = build_module(module, out)
            produced = sorted(p for p in out.rglob('*') if p.is_file())
            if not produced:
                errors.append(f'{path.name}: build() wrote no files')
            for source in produced:
                rel = source.relative_to(out)
                files += 1
                if source.suffix.lower() == '.svg':
                    errors.extend(f'{path.name}: {error}' for error in svg_errors(source))
                target = ROOT / 'data' / module.TOPIC / rel
                if not target.is_file():
                    differences += 1
                    errors.append(f'{path.name}: data/{module.TOPIC}/{rel} is missing')
                elif source.read_bytes() != target.read_bytes():
                    differences += 1
                    errors.append(f'{path.name}: data/{module.TOPIC}/{rel} differs from a fresh build')
            for rel in stale_files(out, ROOT / 'data' / module.TOPIC):
                differences += 1
                errors.append(f'{path.name}: data/{module.TOPIC}/{rel} is stale (not produced by build)')
            errors.extend(f'{path.name}: {error}' for error in claim_errors(module, values))
            errors.extend(f'{path.name}: {error}' for error in recorded_errors(module))
    for error in errors:
        print(f'ERROR: {error}')
    print(f'figures: {len(modules)} modules, {files} files, {differences} differences, {len(errors)} errors')
    return 0 if not errors else 1


def build_all():
    modules = discover()
    files = 0
    for path in modules:
        module = load_module(path)
        errors = contract_errors(module)
        if errors:
            for error in errors:
                print(f'ERROR: {path.name}: {error}', file=sys.stderr)
            return 1
        values = build_module(module, ROOT / 'data' / module.TOPIC)
        produced = sorted(p for p in (ROOT / 'data' / module.TOPIC).rglob('*') if p.is_file())
        for source in produced:
            if source.suffix.lower() == '.svg':
                for error in svg_errors(source):
                    print(f'ERROR: {path.name}: {error}', file=sys.stderr)
                    return 1
        files += len(produced)
        for error in claim_errors(module, values) + recorded_errors(module):
            print(f'ERROR: {path.name}: {error}', file=sys.stderr)
            return 1
    print(f'figures: {len(modules)} modules, {files} files')
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    sys.exit(check() if args.check else build_all())
