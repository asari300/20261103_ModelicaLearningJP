# S197 `chapter-bodies-audit-a`

| | |
| --- | --- |
| 日付 | 2026-12-23（2026-12-24 に再開して締めた） |
| ブランチ | `feature/s197-chapter-bodies-audit-a` |
| worktree | `.git-worktree/s197-chapter-bodies-audit-a` |
| Phase | 保守（01〜12 章の本文の独立の監査） |
| セッション文書 | `doc/sessions/S197-chapter-bodies-audit-a/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

01〜12 章の本文の、説明・条件・一般化（「なぜ」「いつ」「いつも」）を、書き手とは別に監査する。数字は `CLAIMS` などの試験が守っているので、説明の根拠が再計算・記録と合うか、条件が抜けていないか、他の章・用語集・演習・掘り下げ資料と食い違わないかを見る。確認した誤りは、失敗する試験で再現してから最小に直す。

## 決めたこと

- 手元の omc は 1.28.0-dev.beta.2（開発版）で、教材と CI の 1.27.2 ではない。版によらない原則（初期条件の不足と過剰、`replaceable`、`stream` 変数の式の数）だけに使い、数値は章の根拠にしない。1.27.2 の読者向けの注意は弱めていない（既定で進めた）。
- 外部ライブラリは実行しない（11・12 章は CI の記録の値）。
- 上限を超えている章・上限ちょうどの章は、直す前の字数を超えない。削ったのは重複する文だけ（監査報告 §5）。
- 03 章の「接続の式の中身は 04 章です。」は、いったん削ったが戻した。S196 の `tests/test_omc_version_drift.py` が 03 章の行番号で影響の行を引いており、行がずれて落ちたため（既存の試験は変えない）。
- 見送り 5 件（誤りと言えない、または一次資料が要る）は監査報告 §4。

## やったこと

- 監査報告 `doc/audit/2026-12-23-chapter-bodies-a.md`。
- 記録 `data/chapter-bodies-2026-12-a/`（omc の 1 回の実行: `principles.mo`・`principles.mos`・`principles.txt`、来歴 `provenance.md`）。
- 試験 `tests/test_chapter_bodies_a.py`（30 件。`tests/validation_groups.json` の core に登録）。
- 章 10 本（01・03・04・05・06・08・09・10・11・12）、`book/glossary.md`、`src/marimo/ch03_declaration_equation_count.py`、`slides/chapters/` の対応する 10 枚。
- セッション文書、本記録、索引の行（`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`）、yomiyasu の記録。

## 検証

- 新しい試験 30 件（`tests.test_chapter_bodies_a`）。直す前の章に当てると 20 件が落ち、直した後は 30 件とも通る（約 0.1 s、SKIP 0）。
- 同じ範囲の既存の試験（`test_book_shape`・`test_ch02`・`test_ch04`・`test_ch06`・`test_ch07`・`test_chapter_exercises_a`〜`c`・`test_chapter_fixes_2026_12`・`test_chapter_run_status`・`test_marimo_prose_numbers`・`test_entry_docs_counts`・`test_book_commands`・`test_book_excerpts`・`test_modelica_model_counts`）は通る。直す途中で `test_chapter_fixes_2026_12`（09 章の字数 4950）と `test_omc_version_drift`（03 章の行番号）が落ち、字数の削りと 1 文の戻しで直した。
- 字数（`inventory.py`）: 01 4264→4262、03 3995→3998、04 3997→3997、05 5933→5932、06 3500→3500、08 6511→6503、09 4948→4949、10 3490→3506、11 6102→6083、12 6656→6653（02・07 は変えていない）。
- marimo: `marimo check` と スクリプト実行（`ch03_declaration_equation_count.py`）rc=0。ブラウザの検査（`marimo_browser_check.py`、omc のボタンは押さない）: ノート 1 本、部品 1、不具合 0。
- `validate_all.py`（core 全体）: PASS=1415 FAIL=0 SKIP=0（2151 s。main の b59bf9b は切った後に進んでおらず、merge は不要。最後のコミット 7392875 の状態。最初の回は 1414 通り・1 落ち（S196 の行番号の試験）で、直して回し直した）
- `check_docs.py`: スライド OK、リンク 文書 778 件・相対リンク 1913 件・切れ 0 件。`validate_repository.py`: 0 エラー。`build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。`build_slides.py`: 36 章・489 枚（変えた章の分を再生成）。`build_catalog.py build`: `catalog/` に差なし。
- サイト: `npm ci --prefer-offline` と `npm run build`（`ASTRO_TELEMETRY_DISABLED=1`）が成功（164 ページ）、`tests.test_site_build` 15 件 OK。
- 手元の CPU は実行の前に idle 40 % 以上・使える RAM 2000 MB 以上を確かめた。ほかのワーカーの `validate_all` が回っていないことも確かめてから core を回した。
- 漏洩検査（ログイン名・メール・トークン・`/home/`・ホスト名・課金語）: ステージした差分で 0 件。作者のメールは noreply だけ。
- CI: S197 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- omc 1.27.2 での再実行（導入されていない）。初期条件・`replaceable`・`stream` の確認は 1.28.0-dev.beta.2 だけの結果。
- 見送り: 05 章「5/dt 回積み上がる」（保守的な上限）、「auto が既定になった版」の【未確認】、08 章のエネルギーの減少の条件、03 章「7 つの種類」の数え方、08 章 3.99e-4 K の原因。
- 章の外: `book/deep-dive/solvers/l1-9-initialization.md` の「多すぎると矛盾」、`book/chapters/14-clara.md` の「この章の数値はすべて」。
- 判断が要る事項は `doc/sessions/S197-chapter-bodies-audit-a/解説書.md` の「次回」。
