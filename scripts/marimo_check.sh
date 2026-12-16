#!/bin/sh
# S053: src/marimo/ch*.py と、S150 の dd_*.py（ソルバーの掘り下げ資料のノート）を marimo check にかけ、各ノートブックをスクリプトとして実行する。
# omc が PATH にあっても、ボタン（run_button）を押さないので動かさない。
# MODELICALEARNING_STRICT_OMC=1 のときだけ omc のセルも動かし、値が合わなければ失敗する（CI の openmodelica ジョブ）。
set -eu
cd "$(dirname "$0")/.."
BIN=${MARIMO_VENV:-.venv-marimo}/bin
"$BIN/marimo" check src/marimo/ch*.py src/marimo/dd_*.py
for f in src/marimo/ch*.py src/marimo/dd_*.py; do
    "$BIN/python" "$f"
    echo "ran $f"
done
# S095: STRICT のノートが、途中で止まった omc（代役）で失敗することの試験。marimo が要るのでここで動かす
"$BIN/python" -m unittest tests.marimo_strict
