# S147 `solver-deep-dive-audit`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s147-solver-deep-dive-audit` |
| worktree | `.git-worktree/s147-solver-deep-dive-audit` |
| Phase | ソルバーの教材（通し監査） |
| セッション文書 | `doc/sessions/S147-solver-deep-dive-audit/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

`book/deep-dive/solvers/` の入口と 25 ページを、数字の裏づけ、ページの間の整合（S145 が残した 4 件を含む）、用語、L1 の読みやすさ、12 の要件の対応、出典、形の観点で通して監査し、誤りは直す。読んだだけの指摘は失敗する試験で再現してから直す。

## 決めたこと

- 137.6 s は計算の誤りでも再初期化でもなく、刻みの終わりでしか切替を見つけない遅れの積み上がり。CSV は作り直さない。L3-6 の原因の記述を訂正した。
- dassl の元のコードは、手引き（DASPK2.0）とソース（DDASKR）の両方を書き、関係は【未確認】。
- 新しい出典の番号は足していない（既存の [474]・[362]・[311] を使った）。
- 欠けている主題は提案だけ。ページは足していない。
- 所有者の判断待ち（既定で進めた）は解説書の「次回」に 1 件 1 行。

## やったこと

- 本文: `book/deep-dive/solvers/` の 20 ページと入口（監査報告の指摘表）。4000 字超だった 7 ページを 4000 以下に（最大 3999）。`book/references.md`・`doc/research/sources-book.json` は [554]〜[556] の題の注記だけ。
- 試験: `tests/test_solver_audit.py`（13 件。`tests/validation_groups.json` に登録）、`tests/browser_ui.py` に `test_deep_dive_mermaid_syntax`。
- 文書: `doc/audit/2026-12-17-solver-deep-dive.md`、`doc/yomiyasu/2026-12-17-S147-solver-deep-dive-audit.md`（と索引の 1 行）、`doc/sessions/S147-solver-deep-dive-audit/`、`doc/sessions/README.md`・`doc/plan/rebuild.md` に各 1 行。

## 検証

- 実行した（手元）: 修正前の `main` の写しに `tests/test_solver_audit.py` を当てると 6 件が落ちた（字数・出典の注記・137.6 s の原因・dassl の書き方・用語・cvode の理由。その後に足した導線の試験 1 件も旧状態で落ちる）。修正後は 13 件すべて通る。
- 実行した（手元）: `build_figures.py --check` は 36 モジュール、346 ファイル、差分 0、誤り 0。
- 実行した（手元）: `tests/test_solver_*.py`・`test_deep_dive_shape.py`・`test_references_status.py` の 102 件（`test_solver_audit` 12 件を含む）が OK。その後 `test_solver_audit` は 13 件。
- 実行した（手元）: 137.6 s を、解析解の 1 s 格子（純 Python）で再現。127 回・最大 137.637 s、刻み 10 s で 124 回。omc・FMPy は動かしていない。
- 実行した（手元）: L1-8 の mermaid を `slides/assets/mermaid.min.js` と headless Chromium で描画（成功）。`tests/browser_ui.py` の新しい試験は Playwright が手元の `.venv` に無く、未実行（CI の browser ジョブで回る）。
- 実行した（手元）: `scripts/build_slides.py` は 36 章 489 スライド（差分なし）。`check_docs.py`: 文書 584、相対リンク 1528、切れ 0。
- 実行した（手元）: `scripts/validate_all.py`（core）: PASS=697 FAIL=0 SKIP=0（約 4 分）
- 字数（`prose_chars`）: 25 ページすべて 4000 以下。最大 3999（L1-2）、4000 超だったのは 4268・4005・4222・4244・4041・4057・4003 の 7 ページ。
- 数字: 異なる数字の字面 1298、CLAIMS で守られているもの 1058、試験の字面にあるもの 108、CSV にあるが守りのないもの 92、CSV に無いもの 40（版・年・節・行番号・日付が大半）。重要なものに試験を足した。
- 出典: 引かれている 124 件の状態は本文 106・要旨 12・一部 5・未取得 1。新しい番号 0。非公式のドメイン: bigladdersoftware.com（[554]〜[556]、今回注記）、catiahelp.azurewebsites.net（[460]、注記済み）。
- 未実行: omc・Rumoca・FMPy・商用ツール（新しい実行はしていない）、`mise run site:check`（`site/` を触っていない）。
- ステージした差分の漏洩検査: ログイン名・メール・トークン・`/home/` の追加行 0 件。`git config user.email` は noreply
- セッション記録の `--check`: 親がコミットする（このセッションでは触らない）
- CI の結果: S147 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 判断待ち 6 件（解説書の「次回」）。
- DDASKR の根探索の機能・出力点の扱い、DASPK2.0 との関係は【未確認】。
- 「最大誤差」と「最大差」の混在、L1-2 の濃さ、Dymola の説明の薄さ。
- 欠けている主題の候補（密出力、初期化、Krylov・疎、実時間 ほか）は監査報告に優先順で記録。
