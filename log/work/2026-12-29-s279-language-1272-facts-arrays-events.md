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
- CI: run の ID: 【親が記入】
