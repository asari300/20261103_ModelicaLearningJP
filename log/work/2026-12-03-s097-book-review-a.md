# S097 `book-review-a`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s097-book-review-a` |
| worktree | `.git-worktree/s097-book-review-a` |
| Phase | 本編の第 4 波「全体の読み直し」 |
| セッション文書 | `doc/sessions/S097-book-review-a/` |
| セッション記録 | 親が `log/sessions/` にコミットする |

## 依頼

S094 のレビューが本文を読めなかった章のうち、前半の 10 章（01・02・03・04・06・07・12・14・16・17 章と演習）の読み取りレビュー。本文・コード・試験・設定は直さず、報告を 1 枚書く（`log/review/2026-12-03-s097-book-review-a.md`）。S098 が別の worktree で後半の 11 章を読む。外部モデルのレビューは保留。

## 決めたこと

- 10 章の本文と演習を最初から最後まで読み、数は `omc`・図のモジュール・CI のログ・カタログで突き合わせた。
- 試験の実効性は 20 か所を 1 つずつ変えて動かし、毎回戻した。`omc` は 2 回（`checkModel` と `getVersion`）、`gh run view` は読み取りで 4 回、GitHub の API 3 回、仕様のページ 2 枚。
- ユーザーの判断が要る点は質問せず、解説書の「次回」と報告に貯めた（既定で進めた）。
- 途中で、`CLAUDE.md` の件数（12 ジョブ）を指摘にしかけたが、worktree の `CLAUDE.md` は 13 ジョブに直っていたので取り下げた。

## やったこと

追加したのは `log/review/`・`doc/sessions/S097-book-review-a/`・この記録・索引の 1 行・計画の 1 行・manifest だけ。`book/`・`src/`・`tests/`・`scripts/`・`data/`・`slides/`・`catalog/`・`mise.toml` はコミットに含めない（確かめるための変更はすべて戻した）。

## 検証

- 指摘: 高 0、中 2（確かめた 2）、低 9（確かめた 7、論証 2）、要確認 1。
- 改変した試験: 20 件のうち落ちた 8、落ちなかった 12。毎回 `git status --porcelain` は空に戻った。
- `scripts/build_figures.py --check`: 23 モジュール・120 ファイル・差分 0・誤り 0。
- `omc` 1.27.2: 9 モデルの `checkModel` が本文と一致（23/23、12/12、72/72 ほか）。
- `validate_repository.py`・`check_docs.py`・`validate_all.py`・manifest: 下の「締めの検査」に記入。
- CI: run 46954001402（main 9bc0eec、S095 の修正とセッションの記録まで）は 13 ジョブすべて成功（2026-12-03、親が `gh run view` で、run とジョブごとの状態の両方を確認）

## 締めの検査

- `scripts/validate_repository.py`: 0 validation error(s)
- `check_docs.py`: S097 のデッキ OK / 文書 425 件・相対リンク 1199 件中の切れ 0 件
- `scripts/validate_all.py`: `CORE: PASS=247 FAIL=0 SKIP=0`、終了コード 0
- manifest: `chore: regenerate transfer manifest (S097)` で作り直し、`verify` を通す

## 残したこと

- 実行しなかった: `mise run check`・`lang:test`・`rust:test`・`fmi:test`・`browser:test`・`explainers:check`、全ノートブックの `marimo_check.sh`。外部モデルのレビュー（保留）。
- 読めなかった範囲は報告の末尾（ノートブックと図解のソースは一部だけ。10 章の本文と演習はすべて読んだ）。
- 直す順の案は解説書の「次回」。
