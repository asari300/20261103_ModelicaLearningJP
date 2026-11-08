#!/usr/bin/env python3
"""Record detected tool versions; null means unavailable or failed detection."""
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def version(command):
    if not shutil.which(command[0]):
        return None
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=10, check=True)
        return (result.stdout or result.stderr).strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / 'doc/reports/environment.json'


def main():
    output = Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUTPUT)
    data = {'time_utc': datetime.now(timezone.utc).isoformat(), 'os': platform.platform(),
            'cpu': platform.processor() or platform.machine(), 'python': sys.version,
            'rustc': version(['rustc', '--version']), 'cargo': version(['cargo', '--version']),
            'omc': version(['omc', '--version']),
            'openfoam': os.environ.get('WM_PROJECT_VERSION') or version(['foamVersion'])}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(data, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
