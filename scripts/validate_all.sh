#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
PYTHON=${PYTHON:-.venv/bin/python}
if [ ! -x "$PYTHON" ]; then
    printf '%s\n' "Core Python not found: $PYTHON (run scripts/setup.sh or set PYTHON)" >&2
    exit 1
fi
exec "$PYTHON" scripts/validate_all.py "$@"
