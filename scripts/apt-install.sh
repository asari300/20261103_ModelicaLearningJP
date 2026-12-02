#!/bin/sh
# CI 用（S041、S043 で改訂）: apt-get install の取得（--download-only）にだけ時間の上限を付けて、止まったらやり直す。
#   [APT_TRIES=<回数、既定 3>] sh scripts/apt-install.sh <1 回の取得の上限（秒）> <apt-get install の引数...>
# 取得が止まる原因（Ubuntu のミラーが途中で遅くなる。S030・S031〜S037 の run、S041 の run 44454478529）は直せない。
# 上限は root の timeout で掛ける（sudo の外側だと、runner のユーザーは root の apt に信号を送れない）。
# 切るのは取得だけで、dpkg の途中では切らない。取得済みの deb は apt のキャッシュに残るので、やり直しは続きから進む。
# S043: やり直しの前に取得元のミラーを替える。runner の ubuntu.sources は mirror+file:/etc/apt/apt-mirrors.txt を読み、
#   apt は priority が小さい行から使い、**失敗したときだけ**次へ移る（遅いだけでは移らない）。遅いミラーが 1 行目のままだと
#   やり直しが同じミラーを叩くだけになる（run 44454478529）ので、2 回目以降は別のミラーを priority:1 で先頭に足す。
# APT_FAIL_HOOK（任意）: 取得が失敗するたびに sh -c で動かす診断のコマンド（S060。scripts/esi-deb-cache.sh diagnose）。
# 入れる段（2 回目の apt-get install）は取得済みなので速い。キャッシュが無ければ元と同じ（上限なし、ジョブの timeout-minutes が最後の砦）。
set -eu
limit=$1
shift
tries=${APT_TRIES:-3}
list=${APT_MIRRORS_FILE:-/etc/apt/apt-mirrors.txt}       # 環境変数は試験用

# $1 = いま失敗した回の番号。奇数回の後は archive.ubuntu.com、偶数回の後は azure.archive.ubuntu.com を先頭にする
switch_mirror() {
  # 想定の形（URL<TAB>priority:N）でなければ触らない。やり直しだけ続ける
  if ! grep -q 'priority:' "$list" 2>/dev/null; then
    echo "$list が無い、または想定の形でない。ミラーを替えずにやり直す" >&2
    return 0
  fi
  if [ $(($1 % 2)) -eq 1 ]; then m=https://archive.ubuntu.com/ubuntu/; else m=http://azure.archive.ubuntu.com/ubuntu/; fi
  old=$(sed 's/priority:1/priority:9/' "$list")          # 先に読む（同じファイルへ書くので）
  echo "--- $list（切り替え前）" >&2
  cat "$list" >&2
  printf '%s\tpriority:1\n%s\n' "$m" "$old" | sudo tee "$list" >/dev/null
  echo "取得元を $m に替えた" >&2
  # 索引は mirror+file の名前で保存済みで、deb の URL は取得のたびに決まる。ミラー間の版のずれに備えて索引を更新する（失敗しても続ける）
  sudo timeout -k 10 60 apt-get update -q || echo "apt-get update が失敗または 60 秒で止まった。続ける" >&2
}

i=1
while [ "$i" -le "$tries" ]; do
  if sudo timeout -k 10 "$limit" apt-get install -y -q --download-only "$@"; then
    exec sudo apt-get install -y -q "$@"
  fi
  echo "apt-get install の取得が失敗または ${limit} 秒で止まった（${i}/${tries} 回目）" >&2
  # S060: 失敗のたびに診断を出す（次のやり直しが取りかけを消す前に）。診断の失敗は取得の失敗を隠さない
  [ -z "${APT_FAIL_HOOK:-}" ] || sh -c "$APT_FAIL_HOOK" || true
  if [ "$i" -lt "$tries" ]; then switch_mirror "$i"; fi
  i=$((i + 1))
done
exit 1
