# S130 `ch05-solver-default`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s130-ch05-solver-default` |
| worktree | `.git-worktree/s130-ch05-solver-default` |
| Phase | 本編の修正（S119 の食い違いの反映） |
| セッション文書 | `doc/sessions/S130-ch05-solver-default/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

S119 の調査（`doc/research/solvers-2026-12-16.md` の 8 節の 1 と 2）が見つけた 05 章の食い違いを事実に合わせる。出典 [47] の「最新版の既定は auto」は開発版（latest = v2.0.0-dev）の記述で、1.27.2 の既定は dassl。「いつの版から auto か【未確認】」を短い正しい文に置き換える。05 章は字数が上限を超えているので 1 字も増やさない。

## 決めたこと

- 根拠の原文は、直す前に `curl -sL` で取り直した（2026-12-16）。調査の記述と食い違いは無かったので本文を直した。
- 05 章の字数は 5936 → 5933（`doc/sessions/S047-book-plan/inventory.py`）。余裕が 3 字なので、掘り下げへの導線と [323] の Sources の行は入れない（所有者の判断待ち、既定は入れない）。
- [47] の「許容誤差の既定値は確かめられなかった」は 05 章の行から外した（1e-6 は S116 が手元と CI のログで確かめ、144 行に書いてある）。[47] のページに既定値が無いことは台帳に残した。
- 演習 05・図解・marimo の ch05・用語集は「既定は auto」や latest の記述が無く、直していない（grep で確認）。

## やったこと

- `book/chapters/05-numerics.md`（144 行・149 行）、`book/references.md`（[47] の行）、`doc/research/sources-book.json`（[47] の確認日・evidence・checks）、`slides/chapters/05-numerics.html`（`build_slides.py`）。
- セッション文書、索引・計画の行、この記録。

## 検証

- 実行した（手元）: 原文の取り直し。1.27 の手引き `/1.27/solving.html`（題 v1.27.2。「DASSL is the default solver in OpenModelica」）、`/1.27/simulationflags.html`（`dassl (default)`）、latest の `/latest/solving.html`（題 v2.0.0-dev。auto が既定、「DASSL is deprecated and will be removed in OpenModelica 2.0.0」、「DASSL was the solver that auto chose for most models up to version 1.27」）、`/latest/simulationflags.html`（`auto (default)`）、v1.27.2 の `util/simulation_options.c`（`dassl (default)`）と `simulation/simulation_runtime.cpp`（`-s` が空なら DASSL）。
- 実行した（手元）: 05 章の字数 5936 → 5933（`inventory.py`）。
- 手元で実行した既存の記録（今回は実行していない）: omc 1.27.2 の既定は dassl・1e-6（S116）。CI で実行した既存の記録: run 48304977822 のログが dassl・1e-6。
- 未実行: omc の実行（新しい実験はしない）。
- CI の結果: S130 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 締めの検査

- 実行した（手元）: `.venv/bin/python scripts/validate_all.py`（core）は `PASS=435 FAIL=0 SKIP=0 EXPECTED_FAIL=0`。
- 実行した（手元）: `tests.test_references_status`・`tests.test_deep_dive_shape`・`tests.test_book_shape` 27 件 OK。
- 実行した（手元）: `check_docs.py` はデッキ全件 OK、リンクは文書 531 件・相対リンク 1425 件・切れ 0 件。`validate_repository.py` は 0 validation error(s)。`build_slides.py`（36 章 489 枚）の差分は 05 章のスライドだけ。
- ステージした差分の漏洩検査: 下のコミット前に実行（`/home/`・ログイン名・メール・トークンの文字列 0 件）。
- `scripts/handoff.py build` → `verify`: 最後のコミット（manifest の再生成）で実行する。

## 残したこと

auto が既定になった版（1.27.2 と 2.0.0-dev の間まで）は【未確認】。導線と [323] の引用は字数のため見送り（解説書の「次回」）。`doc/plan/book-handoff/wave1b-open-points.md` の U03 は直していない。
