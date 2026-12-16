# S124 `ch21-ch27-solver-facts`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s124-ch21-ch27-solver-facts` |
| worktree | `.git-worktree/s124-ch21-ch27-solver-facts` |
| Phase | 本編の修正（S119 の食い違いの反映） |
| セッション文書 | `doc/sessions/S124-ch21-ch27-solver-facts/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

S119 の調査（`doc/research/solvers-2026-12-16.md` の 8 節）の 3・5・6・7 を、原文を取り直して 21・27 章に反映する。8 節の 4（CVODE の許容誤差）は実験が要るので残す。05 章は S123 の持ち分で触らない。

## 決めたこと

- 根拠の原文は、調査の URL を `curl -sL` で取り直して読んだ（2026-12-16）。調査の記述と食い違いは無かった。
- 出典は [350]〜[353] を足した（1.27 の手引き、Rumoca の docs・`SimOptions`・`auto` の選択）。[260] は最新の版の確認を足して確認日を 2026-12-16 にした。
- 字数: 21 章は 3980 → 3998（型 B、上限 4000）、27 章は 2575 → 3244（型 C、上限 3500）。21 章は重複した文を削って収めた。
- Rumoca の固定版は上げない（所有者の判断待ち）。

## やったこと

- `book/chapters/21-fmu-export.md`: 1.27 系の手引きも Forward Euler が既定と書き、「1.27.2 の手引きは確かめていない」を外した。
- `book/chapters/27-rumoca.md`: 既定の `auto` と許容誤差の既定、`--dt` の公式の説明、最新の版 v0.11.1 を書き、CI の Decay を解いた積分法・CLI の上書きは【未確認】に残した。
- `book/exercises/27-rumoca.md`、`book/figures/explainers/ch21-*`・`ch27-*`（`.src.html` から `mise run explainers:build`。SVG と `.excalidraw` の `v0.11.0` は直接書き換え）、`src/marimo/ch21_*`・`ch27_*`、`book/references.md`、`doc/research/sources-book.json`、スライド（`build_slides.py`）。
- セッション文書、索引・計画の行、この記録。

## 検証

- 実行した（手元）: 原文の取り直し。OpenModelica 手引き `/1.27/`（題 v1.27.2。v1.26.0 と語単位の diff で題の版と著作権の年だけが違う）、`/latest/`（CVODE が既定）、Rumoca の `solvers.md`（main と v0.10.4 が同一）、`solver.rs`・`diffsol.rs`（v0.10.4）、GitHub API の最新（v0.11.1、2026-12-09）と v0.10.4（2026-11-02）。
- 実行した（手元）: `tests.test_references_status` 7 件 OK。`.venv/bin/python scripts/validate_all.py`（core）は `PASS=352 FAIL=0 SKIP=0 EXPECTED_FAIL=0`。
- 実行した（手元）: `check_docs.py`・`validate_repository.py` は締めの検査の欄。
- 未実行: Rumoca・omc の実行（新しい実験はしない）、`mise run explainers:check`（Chromium。CI にない）、`render_excalidraw.py`（esm.sh の取得が要る）、`mise run check`・`lang:test` など。
- CI の結果: S124 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 締めの検査

- 実行した（手元）: `.venv/bin/python scripts/validate_all.py`（core）は `PASS=352 FAIL=0 SKIP=0 EXPECTED_FAIL=0`。
- 実行した（手元）: `check_docs.py` はデッキ全件 OK、リンクは文書 511 件・相対リンク 1381 件・切れ 0 件。`validate_repository.py` は 0 validation error(s)。
- 実行した（手元）: `mise run explainers:build` と `build_slides.py`（36 章 489 枚）。差分は 21・27 章の図解と章のスライドだけ。
- ステージした差分の漏洩検査: `/home/`・ログイン名・メール・トークンの文字列は 0 件。`git log main..HEAD --format=%ae` は noreply のアドレスだけ。
- `scripts/handoff.py build` → `verify`: 最後のコミット（manifest の再生成）で実行する。

## 残したこと

解説書の「次回」: Rumoca の固定版を上げるか、CI に bdf・rk-like の比較を足すか。`src/Modelica/rumoca/README.md:9` の「最新リリース」の記述は古い（持ち分の外）。
