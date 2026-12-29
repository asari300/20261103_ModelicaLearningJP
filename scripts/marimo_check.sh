#!/bin/sh
# S053: src/marimo/ch*.py と、S150 の dd_*.py（ソルバーの掘り下げ資料のノート）を marimo check にかけ、各ノートブックをスクリプトとして実行する。
# omc が PATH にあっても、ボタン（run_button）を押さないので動かさない。
# MODELICALEARNING_STRICT_OMC=1 のときだけ omc のセルも動かし、値が合わなければ失敗する（CI の openmodelica ジョブ）。
# S274: 1 本が落ちても止めず、残りを全部回してから、落ちたものを最後に 1 行ずつ出して 0 でない終了コードで終わる
# （止まると、名前の順で後ろのノートが 1.27.2 で動かず、変更が次の run まで確かめられなかった）。
set -u
cd "$(dirname "$0")/.."
BIN=${MARIMO_VENV:-.venv-marimo}/bin
failed=
fail() {
    echo "failed $1 ($2)"
    failed="$failed
FAILED: $1 ($2)"
}
"$BIN/marimo" check src/marimo/ch*.py src/marimo/dd_*.py || fail "marimo check" $?
for f in src/marimo/ch*.py src/marimo/dd_*.py; do
    "$BIN/python" "$f" && echo "ran $f" || fail "$f" $?
done
# S095: STRICT のノートが、途中で止まった omc（代役）で失敗することの試験。marimo が要るのでここで動かす
"$BIN/python" -m unittest tests.marimo_strict || fail "tests.marimo_strict" $?
if [ -n "$failed" ]; then
    echo "$failed"
    exit 1
fi
