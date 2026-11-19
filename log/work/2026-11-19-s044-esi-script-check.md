# S044 `esi-script-check`

| | |
| --- | --- |
| 日付 | 2026-11-19 |
| ブランチ | `feature/s044-esi-script-check` |
| worktree | `.git-worktree/s044-esi-script-check` |
| Phase | 保守（CI） |
| セッション文書 | `doc/sessions/S044-esi-script-check/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が追加する） |

## 依頼

親から。main e89f091（S042・S043）の CI（run 44457222808）の 1 回目で、`precice-openfoam` だけが failure だった。`curl ... add-debian-repo.sh | sudo bash` が HTTP 200 の HTML を受け取り、root の bash に流した。最小の手当てを入れ、共有ファイルと検査まで 1 セッションで締める。main へのマージ・push は親。

## 決めたこと

- ファイルに取り、1 行目が `#!` で始まる `*sh` のスクリプトであることを確かめてから `sudo bash` で動かす。違えば 15 秒あけて 3 回まで取り直し、毎回 curl の `-w` で HTTP の状態・content-type・最終 URL を出し、なお違えば先頭 20 行を出して exit 1。
- 他の step に、取得した内容を shell に流す形は無かった（静的な検査が通る）。鍵・deb の取得は対象外。
- スクリプトの SHA-256 固定は入れない（公式の更新で落ちる）。解説書の「次回」の候補。
- 追加の事実（親から、作業中）: 再実行（attempt 2）でも同じ step で同じエラー。同じ時刻に手元から 3 回取ると 3 回とも正しいスクリプト。一時的とは言い切れず、runner からの取得にだけ HTML が返っている可能性。原因は【未確認】。そのため診断のログ（状態・先頭 20 行）を足した。取り直しで直るとは限らない。
- HTML が返った原因は【未確認】。

## やったこと

- `.github/workflows/ci.yml`: 「OpenFOAM v2606 を入れる」の 1 行目を、上の取得・確認・実行の形に。
- `tests/test_ci_workflow.py`: `problems()` に「`| sh`・`| sudo bash` で shell へ流している」の検査、その検査の試験 1 件、step の断片を偽の curl・sudo・sleep で動かす 3 件。
- 共有ファイル: `doc/plan/rebuild.md`（0 節、セッション表、進捗表の S042・S043・S044）、`doc/sessions/README.md`、`README.md`（CI、ここまでの作業）、`doc/reports/STATUS.md`、`log/work/` の s042・s043 の CI の欄。
- セッション文書 `doc/sessions/S044-esi-script-check/`。

## 検証

- CI の事実（親が確認）: run 44457222808 は 2 回の試行とも `precice-openfoam` だけ failure（再実行でも同じ）。1 回目の試行は 11 ジョブ成功（`openfoam` 116 秒・`precice` 97 秒・`openmodelica` 242 秒・`browser` 200 秒ほか）、`precice-openfoam` だけ failure（57 秒）。S043 のミラーの切り替えは走らず（「取得元を」が 0 件）。
- `tests.test_ci_workflow`: 15 件合格（直す前は 11 件）。**直す前の ci.yml（HEAD の版）では 4 件が落ちた**（`test_hardening`、`OpenFoamScriptFetch` の 3 件）。
- 偽の curl での断片の確認（合成）: HTML 0 回 → curl 1 回で実行、HTML 2 回 → 3 回で実行、HTML 続く → 3 回で非 0・実行されず・`<!DOCTYPE html>`・状態の行・先頭 20 行（21 行目は無い）を出力。
- `validate_repository.py`: 0 errors。`mise run check`: CORE PASS=122・FAIL 0・SKIP 0（S043 の統合時は 118 件、増えた 4 件は今回の試験）。`check_docs.py`: 全デッキ OK、文書 182 件 / 相対リンク 491 件 / 切れ 0 件。`build_slides.py`: book/ を触らないので走らせていない。
- 実際の `dl.openfoam.com`・runner では、この時点では**未実行**。
- CI（S045 で追記。親が gh で確認）: run 44458511976（main 222c1d4、S044 のマージ。S042・S043・S044 の変更をすべて含む）は 1 回目の試行で 12 ジョブすべて成功（`openfoam` 176 秒、`precice-openfoam` 184 秒、`openmodelica` 98 秒、`precice` 96 秒、`browser` 94 秒、`lang` 62 秒、`buildings` 58 秒、`fmi` 41 秒、`rust` 36 秒、`protocols` 31 秒、`core` 13 秒、`rumoca` 6 秒）。新しい step は 1 回目の取得で `HTTP 200 type=application/x-sh` を受け取り、スクリプトを実行できた（HTML は返らなかった）。`scripts/apt-install.sh` は 7 つの step すべてで通った。**確かめられていない**: 取り直しと HTML の診断の出力（HTML が返らず走っていない）。run 44457222808 で runner に HTML が返った原因は【未確認】のまま。

## 残したこと

- push 後の run で `precice-openfoam` が通るか（run 44458511976 で通った）。HTML が返ったとき（「`#!` で始まらない」）の出力は未確認。
- S043 のミラーの切り替えは、実際の CI で未確認のまま（run 44458511976 でも「取得元を」が 0 件）。
- スクリプトの SHA-256 の固定は、公式が指紋を公開してから（【未確認】）。
- 判断待ち（指摘 2・5・6、REQUIREMENTS.md:6）は変わらない。
