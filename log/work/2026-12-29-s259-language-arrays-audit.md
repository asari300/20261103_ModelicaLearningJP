# S259 `language-arrays-audit`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s259-language-arrays-audit` |
| worktree | `.git-worktree/s259-language-arrays-audit` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S259-language-arrays-audit/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の最初の 3 ページ（L1-1・L1-2・L2-1）と演習・ノート・モデル・記録を、書き手とは別に監査する（A）。main の CI（run 52441958705、omc 1.27.2）の事実を、ページ・検査・記録に反映する（B）。書き手の試験の合格は根拠にしない。見つけた誤りは失敗する試験で再現してから直す。

## 決めたこと

- 数字は、書き手の `arrays.py` を使わない RK4 と別の級数で計算し直した。ユーザーの指示でなく、独立の確認として既定で選んだ。
- 「どの N でも」は直さない（14 個の N で一致）。
- 1.27.2 の csv に列が在った変数（`kSum`・SliceProbe の 4 つ・SizeInferred の 4 つ）は STRICT で必須に戻した。列が無かった変数は、原因が【未確認】なので、モデルを書き直さず「在れば見る」のままにした。
- 診断の写しは S256 の `provenance.md` に節を足す形にした（別のファイルを作らない）。
- 1 つの run の番号だけをページに書く（52441958705。S253 から main にある 51850642662 は元のまま）。

## やったこと

- 確認できた指摘 7 件を直した（`doc/audit/2026-12-29-language-arrays-pages.md`）。本文の誤り 3、出典の誤り・抜け 2、根拠の不正確・古い記述 2。
- `data/language-ci-1272/diag_run52441958705.csv`（48 モデル・260 行）と、`provenance.md` の節、`data/ci-run-numbers-2026-12/ci_runs.csv`・`ci_jobs.csv` の run 52441958705 の行（15 ジョブ）。
- `src/marimo/_dd_language.py` の `arrays` の節（必須の列、`arrays_live_arrayops` の欠けた列の失敗、`L21_VALUES` に `b[2]`）、ノートの文、`.mo` の説明、README の 2 項目。
- 新しい試験 `tests/test_language_arrays_audit.py`（25 件、`validation_groups.json` に登録）。書き手の 3 つの試験は、古い文を要求していた所を事実の文に直した。
- 記録 `data/language-arrays-audit-2026-12/`（独立の計算、omc の再確認、平坦化、仕様の引用 23 項目、抽出の道具）。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、CI の写しだけを読んだ（1.27.2。手元に無い）を分ける。

- 新しい試験 25 件、書き手の 3 つの試験（33・45・46 件）、`test_ci_run_numbers` 17 件、`test_deep_dive_shape` 24 件、`test_entry_docs_counts` 3 件、`test_marimo_prose_numbers` 6 件、`test_fix_propagation_*` 2 件と 13 件、`test_ch07_msl_usage` 11 件、`test_hvac_hx` 21 件、`test_curriculum_gaps` 21 件、`test_references_status` 7 件: すべて通った。
- ノートの STRICT（手元の omc 1.28.0-dev.beta.2）: 終了コード 0（LANG-DIAG の行 773）。`marimo check`: 終了コード 0。
- ブラウザの確認（1 回、omc のボタンは押さない）: 部品 9、変化を確かめた 8、押さなかった 1、不具合 0。
- main（e4b41bc、S261 まで）を取り込んだあとの全 core（`scripts/validate_all.py`）: 2946 件、失敗 0、スキップ 0（1878 秒）。取り込みで衝突した 4 つの文書（索引・計画・yomiyasu の索引・`book/deep-dive/README.md`）は両方残し、README の「結果の csv に出る変数は版で違います」の行は S261 の文のまま、`arrays` の事実は別の行にした。
- 取り込み後: 新しい試験 25 件・書き手の 3 つの試験・`test_ci_run_numbers` 17 件・`test_deep_dive_shape` 24 件・`test_entry_docs_counts`・`test_marimo_prose_numbers` が通った。`check_docs.py` はリンク切れ 0（相対リンク 2282 件）、`validate_repository.py` は 0 件、`build_figures.py --check` は終了コード 0。サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と build）は 228 ページ、`tests/test_site_build.py` 18 件が通った。
- ノートの STRICT と `marimo check`、ブラウザの確認は、main の取り込みの前に実行した（`arrays` の節は取り込みで変わっていない）。
- 1.27.2 の STRICT は手元で動かせない（omc が無い）。main の CI の `openmodelica` ジョブで確かめる。
- CI: S259 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: 3 ページと `book/deep-dive/README.md` の差分の全部、`_dd_language.py` の差分の全部を読んだ。必須に戻した列（`kSum`、`SliceProbe` の 4 つ、`SizeInferred` の 4 つ、`ArrayOps`・`RangeProbe` の列）は、親が取っておいた 1.27.2 のログ（run 52452157985 の `columns:` の行）に全部在る。指摘 1（`BrokenIfVarying` の警告が名指しするのは `x`）は、同じログの警告の行で確かめた。`tests.test_ci_run_numbers` と `tests.test_language_arrays_audit` は 42 件 OK（親が回した）。台帳は変わっていない（720 件）。字数は 3998・3840・3885。写しの csv にランナーのパス・clang のコマンド行は無い。仕様の 23 項目の読み直し、独立の計算、14 個の N の確かめは、ワーカーの報告のままで親は確かめていない。中間のコミットに GitHub の公開のアカウント名と noreply の文字列が試験の中身として 1 回入った（OS のログイン名・ホスト名ではない。履歴は書き換えない）。
