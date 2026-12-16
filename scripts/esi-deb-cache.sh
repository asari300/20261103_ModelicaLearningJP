#!/bin/sh
# CI 用（S060）: ESI 版 OpenFOAM の deb（名前が openfoam で始まる 6 個、約 78 MB）を actions/cache に出し入れし、取得が失敗したときの取りかけを診断する。
#   sh scripts/esi-deb-cache.sh restore  <キャッシュのディレクトリ> [archives]   cache → apt の archives へ戻す（root で動かす）
#   sh scripts/esi-deb-cache.sh stage    [archives] <キャッシュのディレクトリ>   archives → cache へ集める（入れた後に。$GITHUB_OUTPUT に count=N。環境変数 ESI_DEB_MIN 個に満たなければ count=0）
#   sh scripts/esi-deb-cache.sh verify   <キャッシュのディレクトリ> <SHA-256 の一覧>  戻した deb が一覧と過不足なく一致するか。$GITHUB_OUTPUT に result=ok|nolist|mismatch（S134）
#   sh scripts/esi-deb-cache.sh stale    <キャッシュのディレクトリ> [archives] [一覧]  戻した deb のほかに apt が取った ESI の deb があれば警告。一覧があれば配布元の索引にまだあるかも見る（取れなければ警告して続ける）
#   sh scripts/esi-deb-cache.sh diagnose [partial]                               取りかけの名前・大きさと、テキストなら先頭 20 行（root で動かす）
# 戻した deb は、(a) 一覧と一致したら配布元に接続せず apt-get install ./*.deb で入れる（S134。一覧は repo の署名つき索引から作る）。
# (b) 一覧が無ければ archives へ置き、apt が配布元の索引のハッシュと照合して使う（従来。dpkg -i で直接入れない）。(c) 一致しなければ使わない。
set -eu
cmd=${1:?}
archives=/var/cache/apt/archives

case $cmd in
  restore)
    src=$2; dst=${3:-$archives}
    for f in "$src"/openfoam*.deb; do [ -e "$f" ] && cp "$f" "$dst"/ && echo "戻した: $(basename "$f")"; done
    exit 0 ;;
  verify)
    dir=$2; list=$3
    out() { echo "result=$1" >> "${GITHUB_OUTPUT:-/dev/null}"; }
    # 一覧の行（# の行・空行は読み飛ばす）。無ければ従来の経路。落とさない
    entries=$(grep -E '^[0-9a-f]{64}  [^ ]+$' "$list" 2>/dev/null || true)
    if [ -z "$entries" ]; then
      echo "::warning::SHA-256 の一覧（$list）が無い・空。配布元の索引で照合する従来の経路に倒す。キャッシュの deb の SHA-256（一覧にするなら、配布元の索引と突き合わせてから）:"
      (cd "$dir" 2>/dev/null && for f in *.deb; do [ -e "$f" ] && sha256sum "$f"; done) || true
      out nolist; exit 0
    fi
    want=$(printf '%s\n' "$entries" | awk '{print $2}' | LC_ALL=C sort)
    have=$(cd "$dir" 2>/dev/null && ls -1A | LC_ALL=C sort || true)
    if [ "$want" = "$have" ] && (cd "$dir" && printf '%s\n' "$entries" | sha256sum -c --quiet - >&2); then
      echo "キャッシュの deb 全 $(printf '%s\n' "$want" | wc -l) 個が一覧と一致した。配布元に接続せず入れる"
      out ok
    else
      echo "::warning::キャッシュの deb が一覧と合わない（足りない・余計・ハッシュ違い）。キャッシュを使わず配布元から取る。直すには ci.yml のキーの版を上げる（v1 → v2）か、gh cache delete"
      echo "--- 一覧にあるファイル"; printf '%s\n' "$want"
      echo "--- キャッシュにあるファイル"; printf '%s\n' "$have"
      out mismatch
    fi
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
    # 一覧（scripts/esi-debs-<版>.sha256）を作り直すときの材料。配布元の署名つき索引の SHA256 と突き合わせてから使う（S134）
    [ "$n" -eq 0 ] || (cd "$dst" && sha256sum openfoam*.deb)
    echo "count=$n" >> "${GITHUB_OUTPUT:-/dev/null}"
    exit 0 ;;
  stale)
    cache=$2; src=${3:-$archives}; list=${4:-}
    for f in "$src"/openfoam*.deb; do
      [ -e "$f" ] && [ ! -e "$cache/$(basename "$f")" ] && echo "::warning::キャッシュに無い ESI の deb を apt が取った: $(basename "$f")（ci.yml のキーの版を上げる）"
    done
    # S134: 一覧があれば、配布元の索引（1 ファイル）にその SHA-256 がまだあるかを見る。助言だけで、取れなくても落とさない。
    # shortcut: 索引の署名は検査しない（警告を出すかどうかにしか使わない）。判定を何かの許可に使うようになったら Release.gpg を検査する
    entries=$(grep -E '^[0-9a-f]{64}  [^ ]+$' "$list" 2>/dev/null || true)
    [ -n "$entries" ] || exit 0
    idx=$(mktemp)
    if curl -fsSL -m 30 "${ESI_INDEX_URL:-https://dl.openfoam.com/repos/deb/dists/noble/main/binary-amd64/Packages.gz}" 2>/dev/null | gzip -dc > "$idx" 2>/dev/null && grep -q '^Package: ' "$idx"; then
      for h in $(printf '%s\n' "$entries" | awk '{print $1}'); do
        grep -q "^SHA256: $h\$" "$idx" || echo "::warning::キャッシュの deb（SHA-256 $h）が配布元の索引に無い。新しい版が出たか。一覧とキーの版（v1 → v2）を作り直す"
      done
      echo "配布元の索引と突き合わせた"
    else
      echo "::warning::配布元の索引を取れなかった（接続できない、または HTML など）。キャッシュが古いかは確認できなかった。ジョブは続ける"
    fi
    rm -f "$idx"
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
