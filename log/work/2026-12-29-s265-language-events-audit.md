# S265 `language-events-audit`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s265-language-events-audit` |
| worktree | `.git-worktree/s265-language-events-audit` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S265-language-events-audit/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の `events` の 2 ページ（L1-3・L2-7）と演習・ノート・モデル 18 本・記録を、書き手とは別に監査する（A）。CI の omc 1.27.2（run 52464546783、結論は failure。落ちたのは `names` の 1 件で `events` のノートは通った）の事実を、写しの記録・台帳・ページ・ノートの必須の列に反映する（B）。書き手の試験の合格は根拠にしない。

## 決めたこと

- 数字は、書き手の `language_events.py` を使わない計算で取り直した（全部一致）。事象の数は `-lv=LOG_EVENTS` で数えた。
- 確認できた指摘 11 件を、試験で再現してから直した（`doc/audit/2026-12-29-language-events-pages.md`）。新しい試験 31 件のうち、直す前の本文・実装に当てると 14 件が落ちた。
- 帯の無い切替の「止まらない」は、記録が無かったので手元の omc で取り直した（30 秒の上限、ログ 200 MB の上限、自分の組を止める形）。1.27.2 では動かしていない。
- 1.27.2 の csv に在り値も合った離散の変数（`heater`・`nOn`・`nSwitch`・`nReset`）は、`_dd_language.py` の `events` の節で必須に戻した。他の節は触らない。
- 通った照合の値は CI のログに出ないので、`BrokenLoop`・`ThermoNoInit` の行数と最後の時刻を `LANG-DIAG` に出すようにした（照合の件数は変えない）。
- 字数は L1-3 3997、L2-7 3423。本文の文は削らず、版の比べは表に置いた（表は字数に数えない）。

## やったこと

- ページ 2 つ、演習 1 文、用語集 2 行、ノートの文言 5 か所と `_dd_language.py` の `events` の節、書き手の試験 3 か所（上限 3900 → 4000、必須の列の試験、版の文言）。
- `data/language-ci-1272/diag_run52464546783.csv`（19 ラベル、105 行）と `provenance.md` の節、`ci_runs.csv` に 1 行・`ci_jobs.csv` に 15 行。
- 記録 `data/language-events-audit-2026-12/`（独立の計算、omc の再実行と探り 25 通りと 7 つの探りのモデル、`NoBand`、仕様の引用 19 行、抽出の道具）。
- 新しい試験 `tests/test_language_events_audit.py`（31 件、`validation_groups.json` に登録）。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、CI の写しだけを読んだ（1.27.2。手元に無い）を分ける。

- 新しい試験 31 件と書き手の `test_language_events.py` 61 件: 通った。
- ノートの STRICT（手元の omc）: 終了コード 0、`events` の照合 38 件・失敗 0。`marimo check`: 終了コード 0。
- ブラウザの確認（`marimo_browser_check.py`、`--skip-label omc`）: 部品 3、変化を確かめた 2、押さなかった 1、不具合 0。
- ページの字数: L1-3 3997、L2-7 3423（上限 4000）。
- 主な試験の束（main の fa31e77 を取り込んだ後）: `test_language_events_audit`・`test_language_events`・`test_marimo_dd_language`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_marimo_prose_numbers`（188 件）、`test_ch07_msl_usage`・`test_curriculum_gaps`・`test_references_status`・`test_book_commands`・`test_language_names`・`test_fix_propagation_*`（取り込み前に 287 件と 15 件）: 通った。
- 全 core（`scripts/validate_all.py`、fa31e77 を取り込んだ後）: PASS 3161、失敗 0、スキップ 0。
- `check_docs.py`: リンク切れ 0（相対リンク 2323 件）。`validate_repository.py`: 0 件。`build_figures.py --check`: 差分 0・誤り 0（65 モジュール・707 ファイル）。`build_slides.py`: 36 章・489 スライド、差分なし。`build_catalog.py build`: 差分なし。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と build）: 235 ページ、`tests/test_site_build.py` 18 件が通った。
- 1.27.2 の STRICT は手元で動かせない（CI の run 52464546783 で `events` のノートは通った。次の main の CI で、直した必須の列が通るかを確かめる）。
- CI: S265 自身の CI は、マージ後に親が確かめる。run: S265 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: L1-3 の差分の全部と、`_dd_language.py`・書き手の試験の差分を読んだ。帯の無い切替が止まる時刻 4000 ln(10/6) = 2043.3 s を手で計算し直して合った。必須に戻した 4 つの離散の変数（`heater`・`nOn`・`nSwitch`・`nReset`）は、親が取っておいた 1.27.2 のログ（run 52464546783）の `columns:` の行に在り、その run で `events` の照合は通っている（S260 の形は「列が在れば値を比べる」なので、値も比べられていた）。`StepTimeIf` が 1.27.2 で状態事象 1・時間事象 0 であることは、同じログの `stats:` の行で確かめた。足された `print` の 2 行は、必須の列を確かめた枝の中に在る。書き手の試験の字数の上限 3900 → 4000 は、資料の決まり（4000）に合わせた直しで、緩めではない。親が回した試験: `test_ci_run_numbers`・`test_language_events`・`test_language_events_audit`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_deep_dive_shape` は OK。台帳は変わっていない。字数は 3997・3422。写しの csv にランナーのパスは無い。L2-7 の差分、独立の計算、仕様の読み直し、`LOG_EVENTS` の実験、許容と刻みの表は、ワーカーの報告のままで親は確かめていない。core の全体はワーカーが最後の取り込みのあとに回した（PASS 3161）。**統合の時点で main の `openmodelica` ジョブは S263 の 1 件（`FnHoldExt`）で赤い**（S269 が直す）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- `BrokenLoop` の 1.27.2 の最後の行と `ThermoNoInit` の行数は、次の run のログで読める。
- `NoBand` の帯の無い切替は 1.27.2 で動かしていない。
- `StepTimeSmooth` の `h` を変えた分と、帯 4.4〜4.6・4.45〜4.55 は 1.27.2 で動かしていない。
