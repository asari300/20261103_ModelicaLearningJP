#!/bin/sh
# Only the core Python environment and pinned slide dependencies are installed.
set -eu
cd "$(dirname "$0")/.."
PYTHON=${PYTHON:-python3}
VENV_DIR=${VENV_DIR:-.venv}
if [ ! -x "$VENV_DIR/bin/python" ]; then
    if ! "$PYTHON" -m venv "$VENV_DIR"; then
        printf '%s\n' 'venv/ensurepip unavailable. Ask your administrator to install the Python venv/ensurepip package (e.g. python3-venv); or supply a Python with working venv via PYTHON. No system packages were installed.' >&2
        exit 1
    fi
fi
if ! "$VENV_DIR/bin/python" -m pip --version >/dev/null 2>&1; then
    printf '%s\n' 'venv pip/ensurepip unavailable. Ask your administrator to install the Python venv/ensurepip package, then recreate the venv.' >&2
    exit 1
fi
"$VENV_DIR/bin/python" -m pip install -r scripts/requirements-slides.txt
printf '%s\n' "Core environment ready: $VENV_DIR/bin/python"
