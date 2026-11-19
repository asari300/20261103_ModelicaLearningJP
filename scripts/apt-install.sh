#!/bin/sh
# CI 用（S041）: apt-get install の取得（--download-only）にだけ時間の上限を付けて、止まったらやり直す。
#   sh scripts/apt-install.sh <1 回の取得の上限（秒）> <apt-get install の引数...>
# 取得が止まる原因（Ubuntu のミラーが途中で遅くなる。S030・S031〜S037 の run）は直せないので、早く切ってやり直すだけの手当て。
# 上限は root の timeout で掛ける（sudo の外側だと、runner のユーザーは root の apt に信号を送れない）。
# 切るのは取得だけで、dpkg の途中では切らない。取得済みの deb は apt のキャッシュに残るので、やり直しは続きから進む。
# 入れる段（2 回目の apt-get install）は取得済みなので速い。キャッシュが無ければ元と同じ（上限なし、ジョブの timeout-minutes が最後の砦）。
set -eu
limit=$1
shift
for i in 1 2 3; do
  if sudo timeout -k 10 "$limit" apt-get install -y -q --download-only "$@"; then
    exec sudo apt-get install -y -q "$@"
  fi
  echo "apt-get install の取得が失敗または ${limit} 秒で止まった（${i}/3 回目）" >&2
done
exit 1
