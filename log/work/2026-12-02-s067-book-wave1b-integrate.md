# S067 `book-wave1b-integrate`

| | |
| --- | --- |
| 日付 | 2026-12-02 |
| ブランチ | `feature/s067-book-wave1b-integrate` |
| worktree | `.git-worktree/s067-book-wave1b-integrate` |
| Phase | 本編 第 1b 波（P1〜P7、11 章）の波の終わりの統合 |
| セッション文書 | `doc/sessions/S067-book-wave1b-integrate/` |
| セッション記録 | 親が `log/sessions/` にコミットする |

## 依頼

第 1b 波の統合。出典・用語・【未確認】・判断待ちを集め、`glossary.md`・`references.md`・`sources-book.json` に足す。事実の食い違い（36 章、演習 01、`P7.md`）を記録で確かめて直す。枚数と索引を合わせ、章の型の検査の対象を確かめる。S065（29 章）・S066（11 章）は別のワーカーが作業中なので、その章とファイルには触らない。

## 決めたこと

- 出典は [38]〜[63] の 26 件（番号案 [38]〜[50] はそのまま、衝突した 13 件を [51]〜[63] に）。本文の番号は 8 章で振り直した。内容（主張と URL の対応）は変えず、新しい事実は足していない。
- 用語集に 50 件。表記ゆれは多数派に合わせた最小の直し 5 件。意味が分かれるものは直さず判断待ちに。
- 判断待ちは質問せず、`doc/plan/book-handoff/wave1b-open-points.md` に群 a〜i（既定つき）でまとめた。判断はしていない。
- 09・10 章の【未確認】（S012 の run ID と時間窓）は S012 の記録で確かめられたが、本文は直さず表に残した（依頼の範囲外）。
- 外部モデル（Mimo・Qwen・GLM）のレビューは行っていない（保留の指示）。

## やったこと

- 出典: `book/references.md`（「本編の章で足した出典」の節）、`doc/research/sources-book.json`（新規、26 件 + 既存番号の再確認 7 件 + 番号なし 2 件）。本文: 01・05・08・09・10・14・15・32 章の `[n]`。
- 用語: `book/glossary.md`（50 件、SIL / HIL に 1 文）。
- 表記: 28・32・36 章、演習 36、`ch28-controls-step.src.html`（と再生成した `.html`）、ノート `ch28`・`ch36`、08 章の表 1 か所。
- 食い違い: 36 章 `:182`、ノート ch36 の 2 か所、`doc/reports/thermal-closed-loop-validation.md`（末尾に追記 1 行）、`book/exercises/01.md` の問題 5、`doc/plan/book-handoff/P7.md`（413 → 415）、`book/index.md`（5 行を H1 に）。
- 計画: `doc/plan/book.md`（7 節に「第 1b 波は S050〜S064 で済んだ」）、`doc/plan/rebuild.md`（0 節と進捗の表）。
- 試験: `tests/test_book_shape.py` に 1 件（組み直した 11 章がマーカーを持つ）。
- 生成: `slides/chapters/`（10 章分、本文の `[n]` と表記の反映）、`mise run explainers:build`（ch28 の 1 枚だけが変わる）。

## 検証

区分は「手元で実行」「HTTP の状態だけ確認」「未実行」。実行の前に CPU の idle を見た（40% 以上）。

- 手元で実行: `build_figures.py --check` は 9 モジュール 53 ファイル、差 0、エラー 0。
- 手元で実行: `build_slides.py` は 36 章 415 枚（変わらず）。`build_catalog.py build` は差なし。
- 手元で実行: `mise run explainers:build`。変わった HTML は `ch28-controls-step.html` だけ。
- 手元で実行: `validate_repository.py` は 0 errors。`check_docs.py` は文書 288 件・相対リンク 788 件・切れ 0 件。
- 手元で実行: `unittest tests.test_book_figures tests.test_book_shape tests.test_marimo_notebooks tests.test_check_docs tests.test_book_commands tests.test_repository_validation` は 54 件 OK（足した試験 1 件を含む）。
- 手元で実行: `mise run marimo:check`（`.venv-marimo` を作った）。11 本すべて `ran`。
- HTTP の状態だけ確認: `sources-book.json` の 26 件 + 番号なし 2 件に GET。24 件 + 2 件が 200、[54] が 403、[56] が 503。内容は確かめていない。
- 未実行: `mise run check` の全体、`mise run lang:test`、CI、OpenModelica、実機、外部モデルのレビュー。
- CI の結果: S064 は run 46874947434（main 70f05fc）。結果はrun 46874947434（main 70f05fc、S064 まで）と run 46875450352（main 56a2fc0、S065・S066）は、どちらも 13 ジョブすべて成功（2026-12-02、親が `gh run view` で確認）

## 残したこと

- 09・10 章の【未確認】の書き換え、判断待ち群 a〜i、【未確認】16 件（`wave1b-open-points.md`）。
- 01 章の章の地図に 11・29 章を足す（S065・S066 のマージ後）。第 2 波の出典は [64] から。
- `mise install --locked` は pnpm と bun が lockfile に無く失敗した（無関係）。`mise run setup` は通った。
