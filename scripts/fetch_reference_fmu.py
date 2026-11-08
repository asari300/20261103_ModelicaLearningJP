#!/usr/bin/env python3
"""Fetch fixed upstream releases, verify SHA-256, then extract only needed files."""
import hashlib
import io
from pathlib import Path
import time
import urllib.error
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'data/cache/fmi-ssp'
RELEASES = (
    ('Reference-FMUs-v0.0.42.zip', 'https://github.com/modelica/Reference-FMUs/releases/download/v0.0.42/Reference-FMUs.zip', 'b6b4a195b9c0f6bdd3459cd949cbb35fc21ee2049d6dab4cb7a3ba7da63b1e97'),
    ('ssp-standard-v2.0.zip', 'https://codeload.github.com/modelica/ssp-standard/zip/refs/tags/v2.0', '18886b84f7e5814c5c8eed718b5527558d1c01d3153b51402029fb048126f133'),
)
FMU_HASH = '97efc93d9317a4f313a7075aac199107416015dfe394407ff341030861914f96'


def checked(data, expected, name):
    got = hashlib.sha256(data).hexdigest()
    if got != expected:
        raise ValueError(f'{name}: SHA-256 mismatch: {got}')
    return data


def obtain(name, url, digest):
    path = CACHE / name
    if path.exists():
        try:
            return checked(path.read_bytes(), digest, name)
        except ValueError:
            pass  # corrupt or truncated cache: download again (the new bytes are checked too)
    data = checked(download(url), digest, name)
    path.write_bytes(data)
    return data


def download(url, attempts=5, wait=15):
    """github.com が一時的に 5xx を返したり、読み取りの途中で切れたりする（2026-11-08 の CI で 504 が続き、別の run では
    response.read() が TimeoutError になった）。5xx、接続の失敗、読み取りの途中のタイムアウトと切断だけ、待って取り直す。4xx は取り直さない。"""
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code < 500 or attempt == attempts:
                raise
        except OSError:  # URLError、読み取りの途中の TimeoutError、ConnectionError（HTTPError は上で先に扱う）
            if attempt == attempts:
                raise
        time.sleep(wait * attempt)


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    release, schema = [obtain(*entry) for entry in RELEASES]
    with zipfile.ZipFile(io.BytesIO(release)) as z:
        fmu = checked(z.read('2.0/Feedthrough.fmu'), FMU_HASH, 'Feedthrough.fmu')
        (CACHE / 'Feedthrough.fmu').write_bytes(fmu)
        (CACHE / 'reference-fmus-LICENSE.txt').write_bytes(z.read('LICENSE.txt'))
    with zipfile.ZipFile(io.BytesIO(fmu)) as z:
        for name in z.namelist():
            if name.endswith('/'):
                continue
            path = Path(name)
            if path.is_absolute() or '..' in path.parts or '\\' in name:
                raise ValueError('unsafe FMU entry')
            target = CACHE / 'feedthrough' / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(name))
    with zipfile.ZipFile(io.BytesIO(schema)) as z:
        prefix = 'ssp-standard-2.0/schema/'
        for name in z.namelist():
            if name.startswith(prefix) and name.endswith('.xsd') and '/' not in name[len(prefix):]:
                target = CACHE / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(name))
        (CACHE / 'ssp-schema-LICENSE.txt').write_bytes(z.read('ssp-standard-2.0/LICENSE.txt'))
    print('verified hashes and extracted Reference FMU and SSP schemas to', CACHE)


if __name__ == '__main__':
    main()
