# S043 `apt-mirror-fallback`

| | |
| --- | --- |
| 日付 | 2026-11-19 |
| ブランチ | `feature/s043-apt-mirror-fallback` |
| worktree | `.git-worktree/s043-apt-mirror-fallback` |
| Phase | 保守（CI） |
| セッション文書 | `doc/sessions/S043-apt-mirror-fallback/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が追加する） |

## 依頼

親から。main 1e4561d（S041）の CI（run 44454478529）で、`openfoam` だけが failure だった。「OpenFOAM 12 を入れる」の `scripts/apt-install.sh 300` が、遅い Ubuntu のミラーのせいで 3 回とも時間切れになった。最小の手当てを入れ、共有ファイルと検査まで 1 セッションで締める。main へのマージと push は親。

## 決めたこと

- 原因: `apt-install.sh` のやり直しが同じ遅いミラーに戻る。runner の `ubuntu.sources` は `mirror+file:/etc/apt/apt-mirrors.txt` を読み、apt は priority の小さい行から使って、**失敗したときだけ**次へ移る（遅さでは移らない）。出典は actions/runner-images の `configure-apt-sources.sh` と apt-transport-mirror(1)（URL と確認日は解説書）。ログの `Mirrorlist [152 B]` は、AWS 版の 3 行のバイト数と一致した。
- 手当て: 失敗のたびに `/etc/apt/apt-mirrors.txt` の先頭へ別のミラー（archive.ubuntu.com、azure.archive.ubuntu.com の順）を `priority:1` で足し、元の `priority:1` は `priority:9` に下げて残す。`priority:` を含む行が無い・ファイルが無いときは書き換えずにやり直しだけ続ける（実機の中身は【未確認】のため）。替えた後に `apt-get update`（60 秒まで、失敗しても続ける）。
- 回数: 環境変数 `APT_TRIES`（既定 3）。`openfoam` だけ 5。1 回の上限は 300 秒のまま。`openfoam` の `timeout-minutes` は 30→40（最悪 5×300 秒 + 更新 4×60 秒 + 入れる段 約 5 分 + 実行 約 30 秒 = 約 37 分）。他のジョブは据え置き。
- 入れない: `--no-install-recommends`（教材のケースが推奨パッケージを要るか手元で確かめられない）、`Acquire::http::Timeout`（効くか確かめられない）。
- `update` が要るかは確かめていない（索引は `mirror+file:` の名前で保存済みで、deb の URL は取得のたびに決まるので必須ではないと読む）。保険として入れた。

## やったこと

- `scripts/apt-install.sh`: ループを `while` にし、`switch_mirror` を足した。`APT_MIRRORS_FILE`（試験用）と `APT_TRIES` を読む。
- `.github/workflows/ci.yml`: `openfoam` の呼び出しに `APT_TRIES=5`、`timeout-minutes` 40、コメント。
- `tests/test_ci_workflow.py`: 静的な検査が `APT_TRIES=N` を読むように。偽の `sudo`・`timeout`・`apt-get` を PATH に置いた合成の試験 4 件と、`APT_TRIES` の合計の検査 1 件、`sh -n`。
- 共有ファイル: `doc/plan/rebuild.md`（0 節、セッション表、進捗表の S041・S042・S043）、`doc/sessions/README.md`、`README.md`（CI、ここまでの作業、件数）、`doc/reports/STATUS.md`、`log/work/2026-11-19-s041-review-wrap.md`（CI の欄）。
- セッション文書 `doc/sessions/S043-apt-mirror-fallback/`。

## 検証

- CI の事実（`gh run view 44454478529 --log` を自分でも確認）: `openfoam` 931 秒 failure、取得 450 MB、1 回目の後 302 MB、2 回目の後 278 MB、3 回目の後は【未確認】（ログに出ない）、3 回とも `us-east-2.ec2.archive.ubuntu.com`。`precice` 98 秒・`precice-openfoam` 214 秒など 11 ジョブ成功。11-08 の run 42474954787 の `openfoam`: 「OpenFOAM 12 を入れる」486 秒、その後の step の合計 約 28 秒。
- CI（親が確認）: run 44457222808（main e89f091、S042・S043）は 2 回の試行とも 11 ジョブ成功、`precice-openfoam` が ESI のスクリプトの取得で HTML を受け取り failure（S044）。S043 のミラーの切り替えはこの run では走らなかった（効果は未確認）。
- CI（S045 で追記。親が確認）: S043 を含む run 44458511976（main 222c1d4、S044 のマージ）は 1 回目の試行で 12 ジョブすべて成功（`openfoam` 176 秒、`precice` 96 秒ほか）。ただしログに「取得元を」が 0 件で、ミラーの切り替えは走っていない（Ubuntu のミラーが速く、やり直しが起きなかった）。**S043 の効果は実 CI で未確認のまま**。
- `sh -n scripts/apt-install.sh`: 通った。
- `tests.test_ci_workflow`: 11 件合格。**直す前の `apt-install.sh`（HEAD の版）では 2 件が落ちた**（`test_the_mirror_is_switched_before_each_retry`、`test_number_of_tries_follows_apt_tries`）。
- `build_slides.py`: 36 章 384 枚。
- `validate_repository.py`: 0 errors。`mise run check`: CORE PASS=118・FAIL 0・SKIP 0（S041 の統合時は 113 件、増えた 5 件は今回の試験）。`check_docs.py`: 全デッキ OK、文書 179 件 / 相対リンク 483 件 / 切れ 0 件。
- `render_slides.py`（Playwright）: Chromium が無く走らせていない（通っていない）。図は既存のクラスだけで描いた。
- `lang:test` などの任意群: 走らせていない（触っていない範囲）。
- 実際の runner・apt・ミラー・`sudo timeout` の下では**未実行**（合成の試験だけ）。

## 残したこと

- push 後の run で（run 44458511976 では走らなかった。遅いミラーの日に見る）、`openfoam` のログに切り替え前の `apt-mirrors.txt` の中身と「取得元を ... に替えた」が出るか、替えた後の `Get:` の取得元と 1 回あたりの MB、`apt-get update` が 60 秒以内に通るかを見る。
- `openfoam12` の `--no-install-recommends` は候補。
- S042 の CI は S043 の push と同じ run で確かめる。
- 判断待ち（指摘 2・6、REQUIREMENTS.md:6）は変わらない。
