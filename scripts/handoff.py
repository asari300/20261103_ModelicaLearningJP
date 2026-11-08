#!/usr/bin/env python3
"""Build/verify a portable inventory. Untracked files travel separately, not in patch.

Excludes handoff/, archives, cache/build/virtualenv directories, secret-like names,
and *.patch/*.diff to avoid recursion and accidental disclosure. Review before sharing:
name-based exclusions cannot identify every secret. Symlinks are rejected.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

EXCLUDED_DIRS = {'handoff', '.git', '__pycache__', 'node_modules', 'target', 'dist', 'cache', '.cache'}
EXCLUDED_NAMES = ('.env', '.env.*', '*.pem', '*.key', '*.p12', '*.pfx', '*credentials*', '*secret*', '*.patch', '*.diff', '*.zip', '*.tar', '*.tar.*', '*.tgz', '*.7z', '*.rar', '*.log', '*.pyc')


def excluded(path):
    parts = Path(path).parts
    return any(p in EXCLUDED_DIRS or p == '.venv' or p.startswith('.venv-') for p in parts) or any(fnmatch.fnmatch(part.lower(), pattern) for part in parts for pattern in EXCLUDED_NAMES)


def git(*args):
    return subprocess.check_output(['git', *args])


def listed(*args):
    return [p.decode('utf-8', 'surrogateescape') for p in git(*args).split(b'\0') if p]


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def files():
    names = set(listed('ls-files', '-z', '--cached', '--others', '--exclude-standard'))
    result = []
    for name in sorted(names):
        if excluded(name):
            continue
        p = Path(name)
        if p.is_symlink():
            raise ValueError(f'symlink is not supported: {name}')
        if p.is_file():
            result.append({'path': name, 'size': p.stat().st_size, 'sha256': digest(p)})
    return result


def build(base):
    base = git('rev-parse', '--verify', base + '^{commit}').decode().strip()
    tracked = set(listed('ls-files', '-z', '--cached')) | set(listed('ls-tree', '-rz', '--name-only', base))
    paths = sorted(p for p in tracked if not excluded(p))
    patch = git('diff', '--binary', '--no-ext-diff', base, '--', *[':(literal)' + p for p in paths]) if paths else b''
    output = Path('handoff'); output.mkdir(exist_ok=True)
    (output / 'worktree.patch').write_bytes(patch)
    manifest = {'git_base': base, 'created_utc': datetime.now(timezone.utc).isoformat(), 'files': files()}
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')
    print(f"manifest: {len(manifest['files'])} files; patch: {len(patch)} bytes; base: {base}")


def verify():
    manifest = json.loads(Path('handoff/manifest.json').read_text(encoding='utf-8'))
    expected = manifest['files']
    actual = files()
    if expected != actual:
        old = {x['path']: x for x in expected}
        new = {x['path']: x for x in actual}
        for path in sorted(old.keys() | new.keys()):
            if old.get(path) != new.get(path):
                print('mismatch:', path)
        return 1
    print(f"verified: {len(actual)} files (base {manifest['git_base']})")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    b = sub.add_parser('build'); b.add_argument('--base', required=True)
    sub.add_parser('verify')
    args = parser.parse_args()
    try:
        os.chdir(git('rev-parse', '--show-toplevel').decode().strip())  # git ls-files and handoff/ are relative to the repo root
        if args.command == 'build':
            build(args.base)
            return 0
        return verify()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(f'handoff: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
