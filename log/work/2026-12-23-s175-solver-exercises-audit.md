# S175 `solver-exercises-audit`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s175-solver-exercises-audit` |
| worktree | `.git-worktree/s175-solver-exercises-audit` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S175-solver-exercises-audit/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

S173 が書いたソルバー L1・L2 の確かめる問い 60 問を、書き手とは別の読み手として、解答を見る前に解き直して監査し、再現できた誤りを直す。

## 決めたこと

- 書き手の解説書は、自分の解き直しを終えるまで読まなかった。
- 直すのは再現できた誤りだけ。問いの数（31・29）と見出しの型は変えない。ページ本文と `src/` は触らない。
- 型（`book/deep-dive/README.md`）に確かめる点を 5 項目足した。S174 への申し送りにする。
- ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 新規: `doc/audit/2026-12-23-solver-exercises.md`、`doc/sessions/S175-solver-exercises-audit/{slides.html,解説書.md}`、`doc/yomiyasu/2026-12-23-S175-solver-exercises-audit.md`、この記録。
- 変更: `book/deep-dive/solvers/exercises/{l1,l2}.md`（12 件の指摘の直し）、`tests/test_solver_exercises.py`（CHECKS 5 問を拡張、FACT 4 つ）、`book/deep-dive/README.md`、索引 3 つ（`doc/sessions/README.md`、`doc/yomiyasu/README.md`、`doc/plan/rebuild.md`）。

## 検証

- 実行した（手元）: 60 問を解き直し（`src/Python/solvers/` の関数を問いの呼び方で実行。数秒）。解答の数字 305 個は全部合っていた。誤りは理由・問いの文の 15 件（中 3、低 11、未再現 1）。
- 実行した（手元）: `tests/test_solver_exercises.py` 6 件 OK（約 10 秒）。
- 実行した（手元）: yomiyasu のスキル（run、種類 manual。`--no-record` のため verify は未実行）。
- `scripts/validate_repository.py`: 0 validation error(s)
- 最終の `scripts/validate_all.py`（core、main は ceada0e のまま）: PASS=1058 FAIL=0 SKIP=0（約 35 分。load average 11〜14 の中で実行）。
- `check_docs.py`（`.claude/skills/session-docs/check_docs.py`）: 文書 679 件、リンク 1786 件中の切れ 0 件。
- manifest の `verify`: 最後のコミットで実施
- 差分の漏洩検査（`/home/`・ログイン名・メール・トークン）: 追加行 0 件（`git log main..HEAD --format=%ae` は noreply のみ）
- `build_figures.py --check`・`build_slides.py`: 未実行（図・章に触れていない）
- CI（push 後）: S175 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- セッション記録の `--check`: 親が行う。

## 残したこと

- `events.crossings_seen` が格子点の零点を数えない癖と、格子が区間の外まで延びる癖（`src/` は触らない。答に反例を書いた）。
- `mise install --locked` は全体の bun・pnpm の固定で失敗した。`sh scripts/setup.sh` で `.venv` を作った。
