# S149 `optimization-deep-dive-audit`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s149-optimization-deep-dive-audit` |
| worktree | `.git-worktree/s149-optimization-deep-dive-audit` |
| Phase | 最適化の教材（通し監査） |
| セッション文書 | `doc/sessions/S149-optimization-deep-dive-audit/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

`book/deep-dive/optimization/` の入口と 27 ページを、数字の裏づけ、ページの間の整合、乱数の結果の書き方、用語、入口からの導線と網羅性、欠けている主題、出典、形の観点で通して監査し、誤りは直す。読んだだけの指摘は失敗する試験で再現してから直す。

## 決めたこと

- 数字の誤りは無かった。古くなった記述（「実行していません」「準備中」「L3-2 の予定」）、L1-1 の誤った案内（失敗の入れ方は L1-7）、入口の導線の漏れ、L1-4 の字数超過を直した。
- 新しい出典の番号は足していない。
- ヤコビアンと Jacobian はそろえない（字数が増える）。用語集に書いた。
- 欠けている主題は提案だけ。ページは足していない。
- 所有者の判断待ち（既定で進めた）は解説書の「次回」に 1 件 1 行。

## やったこと

- 本文: `book/deep-dive/optimization/` の入口と 17 ページ（監査報告の指摘表）。L1-4 を 3998 に。`book/glossary.md` に 3 語、`book/deep-dive/solvers/index.md` に問いの表 1 行。
- 試験: `tests/test_optimization_audit.py`（28 件。`tests/validation_groups.json` に 1 行）。
- 文書: `doc/audit/2026-12-17-optimization-deep-dive.md`、`doc/yomiyasu/2026-12-17-S149-optimization-deep-dive-audit.md`（と索引の 1 行）、`doc/sessions/S149-optimization-deep-dive-audit/`、`doc/sessions/README.md`・`doc/plan/rebuild.md` に各 1 行。

## 検証

- 実行した（手元）: 修正前のページに `tests/test_optimization_audit.py` を当てると 14 件が落ちた。修正後は 28 件すべて通る。
- 実行した（手元）: `build_figures.py --check` は 38 モジュール、362 ファイル、差分 0、誤り 0。
- 実行した（手元）: `tests/test_deep_dive_shape.py`・`test_references_status.py`・`test_optimization_*.py`・`test_solver_audit.py` と今回の試験の 260 件が OK（修正前の基準は 234 件 OK）。
- 実行した（手元）: URL 166 件がすべて応答。58 件の DOI は doi.org のハンドル API で解決し、Crossref の題・年・第 1 著者がページと一致（年の差は本の刊行年の違いの 3 件）。
- 字数（`prose_chars`）: 27 ページすべて 4000 以下。最大 3998（L1-4）、4000 超だったのは 4141 の L1-4 だけ。
- 数字: 異なる数字の字面 2374、CLAIMS で守られているもの 1743、既存の試験の字面にあるもの 345、CSV にあるが守りのないもの 245、CSV に無いもの 41（版・年・節・出典の番号・見積もりが大半）。重要なものに試験を足した（52 件が守る側に移った）。
- 出典: 引かれている 166 件の状態は本文 96・一部 7・要旨 63。新しい番号 0。非公式の写しを公式として引いているもの 0。
- 未実行: omc・FMPy・実験の再実行（新しい実行はしていない）。
- 実行した（手元）: `scripts/validate_all.py`（core）: PASS=756 FAIL=0 SKIP=0（約 3 分 45 秒）。`--site`: core 756 件に加え SITE 14 件 PASS（`mise run site:check` も 14 件 OK、`npm ci` 込み）。
- 実行した（手元）: `check_docs.py`: 文書 596、相対リンク 1550、切れ 0。`validate_repository.py`: 0 error。`build_slides.py`: 36 章 489 スライド（差分なし）。
- ステージした差分の漏洩検査: ログイン名・メール・トークン・`/home/` の追加行 0 件。`git config user.email` は noreply
- セッション記録の `--check`: 親がコミットする（このセッションでは触らない）
- CI の結果: S149 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 判断待ち 6 件（解説書の「次回」）。
- 欠けている主題の候補 12 件は監査報告に優先順で記録。
