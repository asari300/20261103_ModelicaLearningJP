#!/bin/sh
# S053: src/marimo/ch*.py を marimo check にかけ、各ノートブックをスクリプトとして実行する。
# omc が PATH にあっても、ボタン（run_button）を押さないので動かさない。
# MODELICALEARNING_STRICT_OMC=1 のときだけ omc のセルも動かし、値が合わなければ失敗する（CI の openmodelica ジョブ）。
set -eu
cd "$(dirname "$0")/.."
BIN=${MARIMO_VENV:-.venv-marimo}/bin
"$BIN/marimo" check src/marimo/ch*.py
for f in src/marimo/ch*.py; do
    "$BIN/python" "$f"
    echo "ran $f"
done
