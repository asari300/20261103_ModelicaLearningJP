# S113 `claim-verification`

| | |
| --- | --- |
| 日付 | 2026-12-09 |
| ブランチ | `feature/s113-claim-verification` |
| worktree | `.git-worktree/s113-claim-verification` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S113-claim-verification/` |
| セッション記録 | 親が `log/sessions/` に入れる |

## 依頼

S109 が見つけた「出典の本文に書かれていない主張」5 か所（28 章の 1 ステップ MPC と位置形 PID・条件つき積分、04 章の acausal、05・08 章の式と方程式の定義、09 章の Colebrook）を、一次情報を取得して検証する。所有者の問いは「検証できる？」。

## 決めたこと

- 支えられたら出典を正しい番号に付け替えるか新しい番号（[195]〜[198]）を足す。片方だけなら出典の範囲に弱める。取得できないものは【未確認】。既存の番号は振り直さない。
- 28 章の条件つき積分の条件はコードと一致するので直さず、「この条件そのものはこのコードの規則であり、出典の形とは違う」と書いた。
- 09 章の Colebrook の定数は 3.7 のまま（MSL の完全粗面の式と同じ）。[198] の 3.71 との差を [54] の行に書いた。
- 08・09 章は字数を増やさない（09 章は「制約と出典」の言い回しを詰めた。「実設計の値ではない」「値は両版で同じ」「（番号なし）」「（14.6 kg/s）」を削った。意味は他の行が持つ）。
- 判断は「次回」に貯めた（5 件）。

## やったこと

- `doc/research/claim-verification-2026-12-09.md`（検証の記録）を新規。
- 章: `book/chapters/04-acausal.md`（13 行、制約と出典）、`05-numerics.md`・`08-basic-models.md`（[51] → [181]）、`09-fluid-media.md`（35 行、制約と出典）、`28-controls.md`（17・28 行、制約と出典）。
- `book/references.md`（[181]・[51] の行、[195]〜[198] の追加、件数の表）、`doc/research/sources-book.json`（[181]・[51]・Åström・Murray の追記、[195]〜[198] の新規）。
- `tests/test_references_status.py`: `S113 で取得` の項に `s113_fetch` を要求。弱い記録の検査から `s113_fetch` のある項を除く。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md` の 1 行。
- 図解・marimo は触っていない（同じ主張の番号つき引用が 0 件）。

## 検証

- 取得: 13 件（`curl`）。200 が 10、403 が 1（MathWorks）、404 が 1（推測違いの URL）、授業のページへの転送が 1（Illinois）。検索 2 回。
- 試験: `tests.test_references_status`・`tests.test_book_shape` 16 件 OK。`validate_all.py`（core）PASS=317 FAIL=0 SKIP=0。`validate_repository.py` 0 件。`check_docs.py` 切れ 0 件（文書 472、相対リンク 1301）。`build_slides.py` 36 章 489 枚。
- 字数（`inventory.py`、前 → 後）: 04 章 3968 → 3998（上限 4000 内）、05 章 5943 → 5973、08 章 6523 → 6523、09 章 4906 → 4906、28 章 5494 → 5679。最初の版は 04 章 4252、28 章 6126 だったが、所有者の判断「字数は今のまま」に合わせ、章は番号と一言にして URL つきの説明を references.md と検証の記録へ移した。04 章は重複していた 1 文「内訳の合計は CI の印字と合います。」と「UTC」も削った。
- 外部への取得に利用者の名前・メール・プロジェクト名を含めていない。
- CI の run: s113 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 28 章の条件つき積分の形、09 章の定数、03 章 72 行の `fixed`、有限制御集合 MPC の最初の文献・MathWorks の clamping（403）、[51] の本文化（解説書「次回」）。
- 実行しなかったもの: `mise run check` の全体、`lang:test`・`fmi:test`・`explainers:build/check`（図解を触っていないため）。重い検査は CI に回す。
