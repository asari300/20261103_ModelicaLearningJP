#!/bin/sh
# CI 用（S060）: ESI 版 OpenFOAM の deb（名前が openfoam で始まる 6 個、約 78 MB）を actions/cache に出し入れし、取得が失敗したときの取りかけを診断する。
#   sh scripts/esi-deb-cache.sh restore  <キャッシュのディレクトリ> [archives]   cache → apt の archives へ戻す（root で動かす）
#   sh scripts/esi-deb-cache.sh stage    [archives] <キャッシュのディレクトリ>   archives → cache へ集める（入れた後に。$GITHUB_OUTPUT に count=N。環境変数 ESI_DEB_MIN 個に満たなければ count=0）
#   sh scripts/esi-deb-cache.sh stale    <キャッシュのディレクトリ> [archives]   戻した deb のほかに apt が取った ESI の deb があれば警告
#   sh scripts/esi-deb-cache.sh diagnose [partial]                               取りかけの名前・大きさと、テキストなら先頭 20 行（root で動かす）
# 戻した deb は apt が索引のハッシュと照合して使う（dpkg -i で直接入れない）ので、署名と索引の検査は通常どおり。
set -eu
cmd=${1:?}
archives=/var/cache/apt/archives

case $cmd in
  restore)
    src=$2; dst=${3:-$archives}
    for f in "$src"/openfoam*.deb; do [ -e "$f" ] && cp "$f" "$dst"/ && echo "戻した: $(basename "$f")"; done
    exit 0 ;;
  stage)
    if [ $# -ge 3 ]; then src=$2; dst=$3; else src=$archives; dst=$2; fi
    mkdir -p "$dst"; n=0
    for f in "$src"/openfoam*.deb; do
      [ -e "$f" ] || continue
      # 入れた後なので apt が検査済みのはずだが、壊れた取得（HTML など）を保存しない念のための検査（deb は ar 形式）
      if [ "$(head -c 8 "$f")" = '!<arch>' ]; then cp -p "$f" "$dst"/; n=$((n + 1)); else echo "deb の形でないので保存しない: $(basename "$f")"; fi
    done
    min=${ESI_DEB_MIN:-1}   # 期待の個数。足りない（一部だけの）キャッシュは保存させない（S095）
    if [ "$n" -lt "$min" ] || [ "$n" -eq 0 ]; then
      echo "::warning::保存する ESI の deb が $n 個（最小 $min 個）。キャッシュを作らない"
      n=0
    fi
    echo "保存する deb: $n 個"
    echo "count=$n" >> "${GITHUB_OUTPUT:-/dev/null}"
    exit 0 ;;
  stale)
    cache=$2; src=${3:-$archives}
    for f in "$src"/openfoam*.deb; do
      [ -e "$f" ] && [ ! -e "$cache/$(basename "$f")" ] && echo "::warning::キャッシュに無い ESI の deb を apt が取った: $(basename "$f")（ci.yml のキーの版を上げる）"
    done
    exit 0 ;;
  diagnose)
    dir=${2:-$archives/partial}
    echo "--- 取りかけ（$dir）"
    [ -d "$dir" ] || { echo "ディレクトリが無い"; exit 0; }
    for f in "$dir"/*; do
      [ -f "$f" ] || continue
      echo "$(basename "$f") $(wc -c < "$f") バイト"
      # grep -I は NUL を含むバイナリを除く。バイナリは端末に流さない
      if LC_ALL=C grep -Iq . "$f"; then head -n 20 "$f" | cut -c1-200 | sed 's/^/    | /'; else echo "    （空またはバイナリ。中身は出さない）"; fi
    done
    exit 0 ;;
  *) echo "知らない命令: $cmd" >&2; exit 2 ;;
esac
