# S267 `language-names-audit`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s267-language-names-audit` |
| worktree | `.git-worktree/s267-language-names-audit` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S267-language-names-audit/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の `names` の 2 ページ（L2-3・L2-4）と演習・ノート・モデル 15 ファイル・記録を、書き手とは別に監査する（A。書き手は仕様を要約で読んでいたので、原文の節を取得して本文の文と 1 つずつ照らす）。CI の omc 1.27.2（run 52470382787）で分かったことを、写しの記録・ページ・ノート・試験に反映する（B）。書き手の試験の合格は根拠にしない。

## 決めたこと

- 数字は、`names.py` を使わない探索の解釈器と `expm1` の厳密解で確かめた（44 行で問題 0）。仕様は原文の HTML を 5 節取得した（上限 6）。
- 確認できた指摘 5 件（`doc/audit/2026-12-29-language-names-pages.md`）。見つけた誤りは、手元の omc の実験と失敗する試験で再現してから直した。
- 1.27.2 の値はログに無い。値の一致は「STRICT が合わなければ落ちる仕組みで run が success」からの推論と書き、ログで確かめたとは書かない。
- 版で変わる形の列（`Iy`・`zone.room.T`・`IkShown`）は、1.27.2 に列があったので必須にした。`BrokenFinalRedeclare` の列は、値が分からないので任意のまま。
- 字数は、run の番号と確認の方法を出典の節（字数に数えない）へ移して収めた。本文の文は消していない。L2-4 は 3995 から 3985、L2-3 は 3248。
- 書き手の試験 2 件は、本文の【未確認】の断定と「run の番号を教材に書かない」を、事実に合わせて書き換えた（run の番号は出典の節にだけ書き、`ci_runs.csv` に行があることを見る形）。

## やったこと

- ページ 2 つ、演習 1 文、用語集 1 項目（拘束型の注と `constrainedby` を書かないとき）、`_dd_language.py` の `names` の節（3 つの `optional=True` を必須に、`BrokenFinalRedeclare` の値を出す 1 行）、台帳 [1170]〜[1172] の読んだ範囲と [1222]・[1223] の追加、`book/references.md`。
- `data/language-ci-1272/diag_run52470382787.csv`（36 モデル、178 行）と `provenance.md` の節、`ci_runs.csv`・`ci_jobs.csv` の run 52470382787 の行（15 ジョブ）。
- 記録 `data/language-names-audit-2026-12/`（独立の計算、omc の再実行と探り、仕様の突き合わせ 26 行、抽出の道具）。
- 新しい試験 `tests/test_language_names_audit.py`（31 件、`validation_groups.json` に登録）。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、CI の写しだけを読んだ（1.27.2。手元に無い）を分ける。

- 新しい試験 31 件、書き手の `test_language_names` 58 件、`test_marimo_dd_language` 46 件、`test_ci_run_numbers` 17 件、`test_deep_dive_shape` 24 件、`test_entry_docs_counts` 3 件、`test_marimo_prose_numbers` 6 件、`test_ch07_msl_usage` 11 件、`test_curriculum_gaps` 21 件、`test_references_status` 7 件、`test_book_commands` 2 件、`test_language_arrays_l12_l21` 45 件、`test_fix_propagation_exercises` 2 件、`test_fix_propagation_notebooks` 13 件: 失敗 0。
- `test_references_status` は、台帳の読んだ範囲を直したあと、件数の表（一部 115 → 120、要旨 210 → 207、合計 761 → 763）を直すまで 1 件落ちた。ほかのセッションのマージで件数が動くと、また合わなくなる。
- ノートの STRICT（手元の omc 1.28.0-dev.beta.2、`.venv-marimo`）: 終了コード 0。照合の件数は書き手の試験が 76 件（`names_live_all` と版で変わる形）と固定する。`BrokenFinalRedeclare` は 1.28.0-dev では結果が出ないので、値の行は手元では出ない（試験の代役の実行では出る）。`marimo check`: `dd_language_names.py` は終了コード 0。
- ブラウザの確認（`.venv-browser`、`dd_language_names.py`、omc のボタンは押さない）: 部品 3、変化を確かめた 2、押さなかった 1、不具合 0。
- ページの字数: L2-3 3248、L2-4 3985（上限 4000）。
- `build_figures.py --check`: 差分 0・誤り 0（707 ファイル）。`check_docs.py`: リンク切れ 0（相対リンク 2328 件、文書 1086 件）。`validate_repository.py`: 0 件。
- 隠れたファイル: 自分が作ったもので無視されたものは `data/cache/` と `__pycache__` だけ（コミットしない）。
- ステージした差分の漏洩検査: `/home/`・メール・課金の語（検査の語を書いた試験の 1 行を除く）0 件。コミットの作者は noreply。
- 全 core（`scripts/validate_all.py`。S263 を取り込んだ main の fa31e77 まで。S265 を取り込む前）: 3161 件、失敗 0、スキップ 0（1839 秒）。S265 を取り込んだあと（main の 6a74f819）の再実行はしていない。CI に回す（親の指示）。
- S265 を取り込んだあと（衝突は `ci_runs.csv`・`ci_jobs.csv`・`provenance.md`・`doc/yomiyasu/README.md` の 4 つ。両方残し、run の番号の昇順）: `test_ci_run_numbers` 17 件、`test_language_names` 58 件、`test_language_names_audit` 31 件、`test_marimo_dd_language` 46 件、`test_references_status` 7 件、`test_entry_docs_counts` 3 件、`test_deep_dive_shape` 24 件、`test_language_events_audit` 31 件、`test_language_events` 61 件、`test_marimo_prose_numbers` 6 件: 失敗 0。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と build、取り込みのあと）: 235 ページ、`tests/test_site_build.py` 18 件が通った。`check_docs.py`: リンク切れ 0（相対リンク 2335 件、文書 1092 件）。`validate_repository.py`: 0 件。
- manifest（`handoff.py build` → `verify`、最後のコミット）: 3698 ファイル、検証済み。
- main の `openmodelica` ジョブは `arrays` の 1 件（`FnHoldExt`）で赤い（S269 が直している。S267 の持ち分ではない）。
- CI: S267 自身の CI は、マージ後に親が確かめる。run の ID: S267 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: L2-3・L2-4・演習の差分の全部と、`_dd_language.py`・書き手の試験の差分を読んだ。必須に戻した列（`Iy`・`Iz`・`Iyc`・`Iyp`、部屋の温度 `room.T`・`zone.room.T`・`roomA.T`・`rooms[1].T` など、`IkShown`）は、親が取っておいた 1.27.2 のログ（run 52470382787）の `columns:` の行に、版で変わる形の 7 モデル（`ImportMulti`・`ImportClash.Use`・`InnerOuterBare`・`InnerOuterOffset`・`NoInner.Use`・`DeclModifier`・`ConstrModifier`）と `UseInsulated` の全部で在る。`BrokenFinalRedeclare.Use` の `room.T` は「在れば見る」のままで、足された `print` は列が在る枝の中。書き手の試験の 2 件の書き換え（本文の【未確認】を外す、run の番号は出典の節にだけ）は、ページの直しに合わせたもので、検査を弱めていない。台帳は [1170]〜[1172] の読んだ範囲が `summary` → `partial`、新規は [1222]・[1223] の 2 件。`references.md` の件数（一部 120・要旨 207・合計 763）は `test_references_status` が通る。字数は 3248・3985。写しの csv にランナーのパスは無い。**main（d731e013。S269 まで）の取り込みは親が行った**: 衝突は `ci_runs.csv`・`ci_jobs.csv`・`provenance.md`（どれも両方残し、run の番号の昇順。52470382787 → 52475830341）と manifest（作り直す）。取り込みのあとに親が回した試験: `test_ci_run_numbers`・`test_language_names`・`test_language_names_audit`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_references_status`・`test_language_arrays_l22`・`test_deep_dive_shape` は 231 件 OK。独立の計算 44 行、仕様との突き合わせ 26 件、手元の実験（`DeclNoConstr`・`EachForms`・`ImportsStar` ほか）は、ワーカーの報告のままで親は確かめていない。core の全体はワーカーが S263 の取り込みの時点で回した（PASS 3161）。そのあとの取り込みの分は CI に回す。ワーカーの逸脱（中身の無い標準入力の Python 2 回、公開のツールを誤った宛先で 1 回呼んで失敗）は報告のとおりで、どれも何も起きていない。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 取りこぼし・逸脱

- 実行した禁止の形: Python を標準入力から渡す `python - </dev/null` を 2 回、誤って発行した（どちらも何も実行されなかった）。アーティファクトの `edit_version` を 1 回、誤った slug で呼んだ（HTTP 400 で何も起きなかった）。ハーネスの拒否は無かった。

## 残したこと

- `BrokenFinalRedeclare` の 1.27.2 の `room.T` は、次の main の CI のログの `LANG-DIAG|BrokenFinalRedeclare.Use|room.T last:` で読める。
- 仕様の 6.4 と 5.4 の食い違い、13.2 と 5.3.3 の食い違い、5.3.1 の「囲むクラスの参照は定数に限る」は、ページに書いていない。
- 06 章の「拘束型」は直していない（用語集に両方を書いた）。
