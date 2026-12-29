# S270 `language-diag-second`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s270-language-diag-second` |
| worktree | `.git-worktree/s270-language-diag-second` |
| Phase | 本編の掘り下げ資料（language の `diag`） |
| セッション文書 | `doc/sessions/S270-language-diag-second/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ（`brief-s270.md`）。言語の資料の `diag` の持ち分で、L2-9「初期化の失敗を読む」と L3-2「診断のフラグと版ごとの文面」を書く。L1-5 の小さな直し 2 点（1.27.2 の `BrokenAssert` の行数を事実にする、「は5 に」の空白）。ノートの `diag` に節を足す（本数は増やさない）。途中で親から、run 52490696887 の `BrokenFinalRedeclare.Use` の値（1.27.2 は置換を効かせた）を L3-2 に書く連絡があった。

## 決めたこと

- 初期条件の数え方は「`fixed = true` の連続の変数 + `initial equation` の式 − 状態の数」。20 回の実行（`init_cases.csv`）の全部で、差の符号と omc の警告の語が合った。
- `InitNonlin` は 4 次 + 1 次の損失の形にした（`T^4` だけだと omc が記号で解いて `start` が効かなかった）。
- ノートの STRICT が必須にするのは、診断が出ない形（5 通り）の式と変数の数・初期値・厳密解との差だけ。手元の版が警告する・止める形（7 通り）と旗つきの 3 通りは `LANG-DIAG` に出すだけ。新しい列は `optional=True`（`Qh`）。
- 旗の実験のため、共有の `src/Python/language/omc_run.py` の `run_language_model` に `options=''` を足した（`setCommandLineOptions` で `-d=` を渡す）。空のときは何も足さず、既存の試験は変わらない。main の `defaults=False` と同じ関数に入る（merge で両方残した）。
- 新しい出典 [1227]（OpenModelica の Scripting API）を台帳に足した（`curl -sL` の取得 4 回）。[310]・[316]・[322] は再読で `checks` を足した。
- run 52487171643（S269 のマージ）・run 52490696887（S267 のマージ）・run 52495073518（S266 のマージ。`UnitBadOff` の警告の行を L3-2 の表に引いた）を `ci_runs.csv`・`ci_jobs.csv` に昇順で足した。`values_run*.csv` と `extract_ci_1272_values.py` で写しを置いた。
- L2-4 のページは `names` の持ち分なので直していない。「直す所」は解説書の「次回」に書いた。
- 1.27.2 で未実行のものは「未実行」と書いた（新しい `Init*` 5 本、旗の文面）。

## やったこと

- 新規: `Init*.mo` 5 本、`refresh_language_diag_init.py`、記録 `data/language-diag/init_*`・`provenance_s270.json`、`l2-9-init-failures.md`、`l3-2-diag-flags.md`、`values_run52487171643.csv`・`values_run52490696887.csv`、`extract_ci_1272_values.py`、`tests/test_language_diag_init.py`、セッション文書、yomiyasu の記録。
- 変更: `diag.py`（初期化の厳密な量）、`omc_run.py`（`options`）、`_dd_language.py`・`dd_language_diag.py`（初期化の節）、`l1-5-read-diagnostics.md`（2 点）、演習 `diag.md`（6 問足して 12 問）、用語集・参考文献・台帳・`coverage.csv`・入口・数の文書。
- L1-5: prose 3992 字（上限 3995）。「は 5 に」は失敗する試験を先に書いてから直した。

## 検証

手元の omc は 1.28.0-dev.beta.2。**新しい 5 モデルと旗の文面は 1.27.2 で未実行**。

- 新しい試験 `tests.test_language_diag_init`: 73 件 OK。関連 14 モジュール（`test_language_diag`・`test_language_diag_audit`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`・`test_fix_propagation_exercises`・`test_curriculum_gaps`・`test_references_status`・`test_deep_dive_shape`・`test_ci_run_numbers`・`test_entry_docs_counts`・`test_cards` ほか）の合計 351 件 OK（main を取り込んだあと）。`test_repository_validation`・`test_ch07_msl_usage`・`test_hvac_hx` は 38 件 OK。
- core の全体（`validate_all.py`、main を取り込む前、26 分）: PASS 3351・FAIL 1・SKIP 0。FAIL 1 は自分の試験が作業木の中に一時フォルダを作る形（`test_tooling.test_no_test_makes_scratch_folders_inside_the_work_tree`）で、直して再実行は 2 件 OK。**直したあと、S271 を取り込んだあとの core の全体は再実行していない**（CPU の都合ではなく、同じ日に 2 回回さない約束。CI の `core` に回す）。
- main（627d3579）を取り込んだあと、関連 45 モジュール 1312 件 OK（650 秒）。`marimo check` 0 件、`dd_language_diag.py`・`dd_language_arrays.py` はスクリプトとして実行できた。
- 記録の作り直し（`refresh_language_diag_init.py`）: 20 回の実行、rc 0。
- ノートの omc のセル（`marimo_browser_check.py`、ボタンを押した）: 92 件の量、合わなかった 0 件、所要 120.1 秒。部品 4・不具合 0。
- `scripts/marimo_check.sh`: 83 ノートがスクリプトとして実行でき、`marimo check` 0 件、`tests.marimo_strict` 7 件 OK（98 秒）。
- `check_docs`: リンク 2360 件中の切れ 0 件。`build_slides`: 36 章・489 枚、差なし。`build_figures --check`: 65 モジュール・707 ファイル・差 0・エラー 0。`build_catalog build`: 差なし。`validate_repository`: 0 件。
- サイト（`npm ci`・`npm run build`、`ASTRO_TELEMETRY_DISABLED=1`）: 240 ページ、`tests/test_site_build.py` 18 件 OK。
- 漏洩検査: 差分（main との差）に対するログイン名・ホスト名・メール・トークンの検索は該当なし（絶対パスの検索は、自分の試験が禁止する文字列を書いた 2 行だけ）。コミットの作者メールは noreply のみ。追跡された `data/cache/` は 0 件。
- CI の run: S270 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: L2-9 の本文（数え方〜`initial equation` は `start` に勝つ）と `InitNonlin.mo`、L3-2 の 2 つの表、`omc_run.py` と既存の試験の差分を読んだ。手で計算し直して合ったもの: `InitNonlin` の f(T) = 100 − 1e-7 (T⁴ − 290⁴) − 0.5 (T − 290) は T = 299.3147 と −324.9332 で 0（95.34 + 4.66 = 100、−407.47 + 307.47 = −100）。Q = −1000 のとき f が最大になるのは T³ = −1.25e6 の T = −107.7 で、最大値は −1000 + 693.8 + 198.9 = −107.3。L3-2 の版の表の 1.27.2 の値（`BrokenAssert` 14 行・2600 s、`BrokenLoop` 8 行・500 s、`FnHoldExt` 112.259 W、`BrokenFinalRedeclare` 9.17915001、`UnitBadOff` の警告と式の空白）は、親が取っておいた run 52487171643・52490696887・52495073518 の `openmodelica` ジョブのログの行と同じ。`omc_run.py` の変更は、`options` が空なら行を足さない形で、既存の呼び方の文を変えない。既存の試験の書き換え（`Init*` を L1-5・L2-8 の試験の対象から外す、誤字の直しに合わせる、run の番号を 1 つ足す）は、新しい試験 `test_language_diag_init.py` が `Init*` と新しい問いを見るので、検査を弱めていない。台帳は [310]・[316]・[322] に読んだ節を足し、新規は [1227] の 1 件。字数は 3832・2876・3992。親が回した試験: `test_ci_run_numbers`・`test_language_diag`・`test_language_diag_audit`・`test_language_diag_init`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_tooling`・`test_cards`・`test_language_annot` は OK。L3-2 の本文の残り、演習 6 問、試験 73 件の中身、`diag.py` は読んでいない。**core の全体は、ワーカーが main の取り込みの前に回して FAIL 1（作業木の中に一時フォルダを作る試験。直した）、直したあとは回していない**（親が `test_tooling` を回して OK。全体は CI に回す）。新しい 5 モデルと旗の文面は 1.27.2 で未実行で、統合の run で初めて動く。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- 新しい 5 モデルと旗の文面の 1.27.2 の値（main に入ったあとの run で読む）。
- L2-4 の出典の節の「次の run のログで読める」は古い（run 52490696887 で読めた）。`names` の持ち分。
- `-d=` の旗の全体（`initialization` だけ読んだ）、`getErrorString` が呼び出しごとに診断を消すか。いずれも【未確認】。
