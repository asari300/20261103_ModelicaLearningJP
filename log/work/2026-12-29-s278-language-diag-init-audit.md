# S278 `language-diag-init-audit`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s278-language-diag-init-audit` |
| worktree | `.git-worktree/s278-language-diag-init-audit` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S278-language-diag-init-audit/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の `diag` の L2-9「初期化の失敗」・L3-2「診断の旗」と演習・モデル 5 本・記録・ノートを、書き手とは別に監査する（A）。CI の omc 1.27.2（run 52511427736、main の 7e27bbe）で初めて動いた `Init*` の値を、ページ・台帳・写しに反映する（B）。書き手の試験の合格は根拠にしない。

## 決めたこと

- 数字は、`diag.py` を使わない計算（`data/language-diag-init-audit-2026-12/indep_numbers.py`。行列の指数関数と 10 進の Newton）で、結果の全部の行を測り直した。ページ・演習の数字はすべて合った。結果は 102 行（100 区間 + 時刻 20000 の重なり）。
- 仕様 8 章と手引き 2 ページを原文で取得した（3 回。上限 6、HTTP 200）。引用の対応は `spec_checks.csv`（13 行）。
- 差 0 でも足りない例（`InitFew` + `initial equation TA = 3`）で、L1-5 の「`Error:` が出ると結果は出ません」に反例が出た。L1-5 は直していない（判断待ち、既定は直さない）。
- 1.27.2 と手元の違い（検査の数の行・`dassl` の警告・`LOG_NLS` の関数評価 6415 回と 6421 回）は、不具合とは書かず表にした。上流には連絡していない。
- L3-2 の run の一覧から、表の行を持たない 2 つ（52433045849・52441958705）を外した。
- 書き手の試験の期待を、事実が変わった所だけ直した（字数の上限 3900 → 4000、「未実行」の文、run の件数 9 → 8、`Qh` の列を必須に）。各所に S278 の注を付けた。検査を弱めてはいない。
- 本文の字数は L2-9 3985（元 3832）、L3-2 3246（元 2876）。上限 4000。

## やったこと

- ページ（`l2-9-init-failures.md`・`l3-2-diag-flags.md`）、演習 `exercises/diag.md`（L3-2-2 の桁）、ノート `dd_language_diag.py`・`_dd_language.py`（「未実行」の記述と `Qh` の列）。
- 記録 `data/language-diag-init-audit-2026-12/`（独立の計算・手元の omc の実験・仕様の引用・抽出の道具）、`data/language-ci-1272/diag_run52511427736.csv`（21 ラベル、153 行）と `provenance.md`、`ci_runs.csv` に 1 行・`ci_jobs.csv` に 15 行。
- 監査報告 `doc/audit/2026-12-29-language-diag-init-pages.md`（確認できた指摘 9 件）。
- 新しい試験 `tests/test_language_diag_init_audit.py`（35 件、`validation_groups.json` に登録）。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、CI の写しだけを読んだ（1.27.2。手元に無い）を分ける。

- 新しい試験 35 件、書き手の `test_language_diag_init` と `test_ci_run_numbers` を合わせて 125 件が通った。あわせて `test_language_diag`・`test_language_diag_audit`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_references_status`・`test_curriculum_gaps`・`test_cards` の 11 モジュール 323 件が通った。
- ノートの STRICT（`dd_language_diag.py`、手元の omc、`.venv-marimo`）: 終了コード 0（106 秒）。`marimo check`: 終了コード 0。
- `check_docs.py`: リンク切れ 0（相対リンク 2395 件、文書 1133 件）。`validate_repository.py`: 0 件。`build_figures.py --check`: 差分 0・誤り 0（707 ファイル）。
- ページの字数: L2-9 3985、L3-2 3246（上限 4000）。
- 全 core・サイト・漏洩検査・manifest: 下の「締めの検査」に書いた。
- CI: S278 自身の CI は、マージ後に親が確かめる。run の ID: 親が記入。

## 取りこぼし・逸脱

- 実行した禁止の形: Python を標準入力から渡す空の heredoc を 1 回、誤って発行した（何も実行されなかった）。`/tmp` に 1 つ一時ファイルを書いてすぐ消した。
- 「重い検査は同時に 1 つ」は、ほかのセッションの全 core が動いているときに、手元の omc の実験を 1 つずつ（空きメモリ 3000 MB 以上、ほかの omc なしのときに）動かした。カテゴリごとに 1 つ、と読んだ。
- 取得した資料は 3 回（上限 6）。ノートの変更は文面と 1 つの照合だけなので、ブラウザの確認はしていない。

## 残したこと

- 足し方を変えた表・境目の掃引・`LOG_INIT_V` は 1.27.2 で未実行。
- L1-5 の「`Error:` が出ると結果は出ません」に例外を書くか（親の判断）。
- `provenance_s270.json` の `not_run_with` は古くなった（生成物。次に作り直すとき直す）。
- 出典の番号 [1262]〜[1266] は使っていない（引いた出典は既存の [310]・[316]・[322]）。

## 締めの検査

- main（410d6efb、S279）を取り込んだあと（`ci_runs.csv`・`ci_jobs.csv`・`provenance.md`・索引・計画の衝突は、両方残して昇順に並べた）: `test_ci_run_numbers`・`test_language_diag_init`・`test_language_diag_init_audit`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_marimo_prose_numbers`・`test_language_diag` の 8 モジュール 252 件が通った。
- 全 core（`scripts/validate_all.py`）: PASS 3518・FAIL 0・SKIP 0（約 25 分）。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と build）: 242 ページ、`tests/test_site_build.py` 18 件が通った。
- ステージした差分の漏洩検査: 該当 0 件（検査の語を書いた試験・検査スクリプトの正規表現の行を除く）。`git log main..HEAD --format=%ae` は noreply だけ。無視された追跡外のファイルは `data/cache/`・`.venv/`・`__pycache__` だけ。
- 手元の omc の実験は 2 回通した（約 90 の実行）。
