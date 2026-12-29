# S279 `language-1272-facts-arrays-events`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s279-language-1272-facts-arrays-events` |
| worktree | `.git-worktree/s279-language-1272-facts-arrays-events` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S279-language-1272-facts-arrays-events/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の L2-2「関数の規則」と L3-1「状態機械」に、CI の omc 1.27.2（run 52516679096）で読めた事実を入れ、L3-1 の 3 モデルの照合を STRICT の必須に上げる。新しい出典の取得は 0 回。

## 決めたこと

- 値は `gh run view 52516679096 --log` を自分で保存して読んだ。`openmodelica` ジョブの行だけを使った（`core` ジョブのログにも試験の出力として `LANG-DIAG` の形の行が出るため）。
- L2-2 は本文を変えず、出典の節だけ直した（3980 字）。`FnHoldExt` の照合は観察のまま。原因は【未確認】のまま。
- L3-1 の必須: `SmStateGraph`・`SmSpec`・`SmSpec(dt=10)` の式と変数の数、`T` の最大誤差（1e-6）、暖房の時間（1e-2）、切り替えの回数（7）。壊した 5 本は観察のまま。
- ブリーフは `BrokenSmNoClock` を「手元と同じ」としたが、ログは結果 3 行・暖房の時間 0（手元は 40004 行・20000 s）で違った。ページには違いをそのまま書いた。

## やったこと

- 試験を先に直して落とし（`tests.test_language_events_sm` が 8 件失敗）、そのあと `_dd_language.py` と L3-1 を直して通した。
- `src/marimo/_dd_language.py`: `_sm_observe` を `_sm_strict` に替え、`sm_live_graphs` を足した。`sm_live_all` は SmWhen、3 本、壊した 5 本の順。
- `book/deep-dive/language/l2-2-functions.md`・`l3-1-state-machines.md`、`data/language-ci-1272/{diag_run52516679096.csv,provenance.md}`、`src/Modelica/language-experiments/events/sm/extract_ci_1272_sm.py`、台帳 `data/ci-run-numbers-2026-12/ci_{runs,jobs}.csv`（1 行と 15 行）。
- 試験: `tests/test_language_events_sm.py`（`Ci1272` の 3 件、STRICT の 4 件を足した）、`tests/test_language_arrays_l22.py`（1 件を直し 1 件を足した）、`tests/test_language_functions_audit.py`（run の集合）。

## 検証

実行した（手元）と、未実行を分ける。omc は 1.28.0-dev.beta.2、marimo は `.venv-marimo`。

- 先に失敗する試験: `tests.test_language_events_sm` は直す前に 8 件が失敗、直したあとは 41 件が通った。
- 関わる試験の束: `test_language_events_sm`・`test_language_arrays_l22`・`test_language_functions_audit`・`test_ci_run_numbers`・`test_language_events`・`test_language_events_audit`・`test_language_diag_audit` の 256 件が OK。そのほかの言語・marimo の試験（`test_language_annot` ほか 13 本）の 521 件が OK。
- STRICT のノート `dd_language_events.py`（`MODELICALEARNING_STRICT_OMC=1`、手元の omc）: 実行した。終了コード 0、`AssertionError` 0 件。`SmStateGraph` 2.14e-08・10380.6 s・7 回、`SmSpec` 9.81e-09・10383 s・7 回、`SmSpec(dt=10)` 1.33e-07・10410 s・7 回で、1.27.2 と同じ。`marimo check`（events・arrays）は 0 件、omc なしの実行は終了コード 0。
- `check_docs.py`: リンク切れ 0（文書 1132 件、相対リンク 2394 件）、スライド OK。`validate_repository.py`: 0 件。
- 字数: L2-2 3980、L3-1 3143（上限 4000）。
- `build_figures.py --check`: 65 モジュール、707 ファイル、差 0、誤り 0。`site:check` と同じ中身（`npm ci`・`npm run build`、`ASTRO_TELEMETRY_DISABLED=1`、`tests/test_site_build.py`）: 18 件 OK。
- 未実行: `mise run check`・core の全体（ブリーフで「回さなくてよい」）。CI の次の run で確かめる。
- CI: run の ID: S279 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: L2-2・L3-1 の差分の全部と、`_dd_language.py` の差分（必須に上げた部分）を読んだ。ページの 1.27.2 の値は、親が run 52516679096 から取っておいた写しの行と同じ（`FnHoldExt` の正 121・負 120・0 が 1 行、`C der(T)` との差 8.52651e-14、`der(T)` ±0.00111111、`FnRecordCopy` の G 14・Gt 14・Ct 188160、`Sm*` の式の数・誤差・暖房の時間、`BrokenSmNoRoot` の警告 3 件、`BrokenSmNoClock` の 3 行）。手元の記録（`sm_runs.csv`）で `BrokenSmNoClock` が 40004 行・20000 s であることも確かめた。**親の誤りの訂正**: 親は依頼と事実の一覧に「L3-1 の 8 モデルは 1.27.2 でも手元と同じふるまい」と書き、ユーザーへの報告にもそう書いた。壊した 5 本のうち 2 本（`BrokenSmNoRoot` の警告の数、`BrokenSmNoClock` の結果の長さ）は違い、ワーカーが見つけた。事実の一覧は直した。必須に上げた照合は 3 モデル × 5 つ（式の数・変数の数・室温の最大誤差 1e-6・暖房の時間 1e-2・切り替え 7 回）で、omc の実行の回数は増えていない。字数は 3980・3143。親が回した試験: `test_ci_run_numbers`・`test_language_events`・`test_language_events_audit`・`test_language_events_sm`・`test_language_arrays_l22`・`test_language_functions_audit`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_deep_dive_shape`・`test_language_documentation`・`test_language_annot` は 409 件 OK。手元の STRICT のノートの実行（ワーカーが 1 回、終了コード 0）は親は回していない。12 行おきの 21 点が直線に載ること・2u/3600 との一致は、親は数え直していない（ログの行の要約とは矛盾しない）。core の全体は回していない（CI に回す）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
