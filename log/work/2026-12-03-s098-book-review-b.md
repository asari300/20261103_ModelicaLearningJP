# S098 `book-review-b`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s098-book-review-b` |
| worktree | `.git-worktree/s098-book-review-b` |
| Phase | 本編の第 4 波「全体の読み直し」 |
| セッション文書 | `doc/sessions/S098-book-review-b/` |
| セッション記録 | 親が `log/sessions/` にコミットする |

## 依頼

S094 のレビューが本文を読めなかった章のうち、後半の 11 章（18・19・20・23・24・27・29・30・31・34・35 章と演習）の読み取りレビュー。本文・コード・試験・設定は直さず、報告を 1 枚（`log/review/2026-12-03-s098-book-review-b.md`）。前半 10 章は S097（別の worktree）。既知の判断待ちは指摘に数えない。外部モデルのレビューは保留。

## 決めたこと

- 11 章の本文と演習をすべて読み、数は標準ライブラリと実物で再計算した。リリースの公開日は `gh api` で照合。
- 試験の実効性は 34 回（30 種）を 1 つずつ変えて動かし、毎回戻した。
- ユーザーの判断が要る点は質問せず、解説書の「次回」と報告に貯めた。

## やったこと

追加したのは `log/review/`・`doc/sessions/S098-book-review-b/`・この記録・索引の 1 行・計画の 1 行・manifest だけ。`book/`・`src/`・`tests/`・`scripts/`・`data/`・`slides/`・`catalog/` はコミットに含めない（確かめるための変更はすべて戻した）。

## 検証

- 指摘: 高 0、中 0、低 11（確かめた 9、論証 2）、要確認 2。
- 手で検算した値: 約 282 個、不一致 0。
- 改変した試験: 34 回（30 種）のうち落ちた 18、落ちなかった 16。改変の後の `git status --porcelain`: 毎回空。
- `scripts/build_figures.py --check`: 23 モジュール・120 ファイル・差分 0・誤り 0。
- `gh run view`（読み取り）: run 46887221268・46892562086・42457703276 のジョブの状態とログを確認。Actions は起動していない。
- 外部ページの読み直し 5 回（Rumoca の README、FOSSEE の Resources、DOE の Spawn、Google Patents、FMI 2.0.5 の共通 API）。
- `validate_repository.py`: 0 validation error(s)。`check_docs.py`: デッキ OK（S098 を含む）/ 文書 425 件・相対リンク 1198 件中の切れ 0 件。`validate_all.py`: `CORE: PASS=247 FAIL=0 SKIP=0 EXPECTED_FAIL=0`、終了コード 0。
- CI: run 46954001402（main 9bc0eec、S095 の修正とセッションの記録まで）は 13 ジョブすべて成功（2026-12-03、親が `gh run view` で、run とジョブごとの状態の両方を確認）

## 残したこと

- 実行しなかった: `mise run check`・`lang:test`・`rust:test`・cargo・`fmi:test`・`browser:test`・`explainers:check`、`marimo_check.sh`、`omc`、参照 FMU の取得。外部モデルのレビュー（保留）。
- 読めなかった章は無い。一次情報の全面的な取り直しはしていない（報告の Q1・Q2）。
- 直す順の案は解説書の「次回」。
