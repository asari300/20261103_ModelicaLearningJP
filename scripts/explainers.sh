#!/bin/sh
# S054: book/figures/explainers/*.src.html を visual-explainer のレンダラで *.html にする。
#   build: 作り直す（検査なし。外部への通信なし）。
#   check: 無視される .explainers-out/ に作り直して描画を検査（Chromium、playwright-core 1.64.1）し、コミット済みの HTML と照合する。
# 使わないもの: --open、<script model>（render.mjs が models:false）。
set -eu
cd "$(dirname "$0")/.."
KIT=.claude/skills/visual-explainer
DIR=book/figures/explainers
case "${1:-}" in
build)
    for src in "$DIR"/*.src.html; do
        node "$KIT/kit/render.mjs" "$src" -o "${src%.src.html}.html" --no-check
    done
    ;;
check)
    npm ci --prefix "$KIT" --ignore-scripts --no-audit --no-fund
    rm -rf .explainers-out && mkdir .explainers-out
    cp "$DIR"/*-diagram.svg .explainers-out/   # <img src> が相対参照なので、描画の検査に要る
    rc=0
    for src in "$DIR"/*.src.html; do
        name=$(basename "${src%.src.html}")
        VISUAL_EXPLAINER_WIDTHS=390,1280 node "$KIT/kit/render.mjs" "$src" -o ".explainers-out/$name.html" || rc=1
        cmp ".explainers-out/$name.html" "$DIR/$name.html" || rc=1
    done
    exit $rc
    ;;
*)
    echo "usage: sh scripts/explainers.sh build|check" >&2
    exit 2
    ;;
esac
