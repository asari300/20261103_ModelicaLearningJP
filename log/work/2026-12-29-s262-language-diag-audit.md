# S262 `language-diag-audit`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s262-language-diag-audit` |
| worktree | `.git-worktree/s262-language-diag-audit` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S262-language-diag-audit/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の `diag` の 2 ページ（L1-5・L2-8）と演習・ノート・モデル 19 本・記録・最大マッチングの実装を、書き手とは別に監査する（A）。CI の omc 1.27.2（run 52452157985）の診断の文面を写しの記録にし、ページの版の記述を事実に合わせる（B）。書き手の試験の合格は根拠にしない。

## 決めたこと

- 数字は、`diag.py` を使わない計算（`expm1` の形、Fraction のガウスの消去）で確かめた。最大マッチングは、平坦化した式から総当たりで数え直した。独立の確認として既定で選んだ。
- 確認できた指摘 9 件を、失敗する試験で再現してから直した（`doc/audit/2026-12-29-language-diag-pages.md`）。
- `BrokenAssert` の 1.27.2 は、ログに文が無くても「出さなかった」と書かない（記録の経路が出さない）。結果の行数は、次の run で読めるよう `diag` の節に出力を 1 行足した（照合の件数は 60 のまま）。
- 版の比べは、L1-5 の版の表に `diag` の 3 行を足した（表は字数に数えない）。字数は 3996・3702。

## やったこと

- ページ 2 つ、演習 1 文、`diag.py` の `ConnDoubleFix` の式 1 行、`_dd_language.py` の `diag` の節に 1 行。書き手の試験 `tests/test_language_diag.py` は、run の番号を足した 2 文を要求する形に直した（弱めていない）。
- `data/language-ci-1272/diag_run52452157985.csv`（19 モデル、129 行）と `provenance.md` の節、`ci_runs.csv`・`ci_jobs.csv` の run 52452157985 の行（15 ジョブ）。
- 記録 `data/language-diag-audit-2026-12/`（独立の計算、平坦化、総当たり、omc の再実行と探り、仕様の引用 7 項目、抽出の道具）。
- 新しい試験 `tests/test_language_diag_audit.py`（28 件、`validation_groups.json` に登録）。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、CI の写しだけを読んだ（1.27.2。手元に無い）を分ける。

- 新しい試験 28 件、書き手の `test_language_diag.py` 87 件、`test_marimo_dd_language`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_references_status`・`test_curriculum_gaps`・`test_ch07_msl_usage` と `test_book_commands`・`test_fix_propagation_*`: 通った（最初の実行は 250 件で、書き手の試験 3 件が、直した文の期待で落ち、直して通った）。
- ノートの STRICT（手元の omc）: 終了コード 0、照合 60 件・失敗 0、`LANG-DIAG|BrokenAssert|rows: 14, last time: 2600.0` が出る。`marimo check`: 終了コード 0。
- ブラウザの確認: ノートの本体（`dd_language_diag.py`）は変えていない（`_dd_language.py` の `print` 1 行だけ）ので、行わなかった。
- ページの字数: L1-5 3996、L2-8 3702（上限 4000）。
- 1.27.2 の STRICT は手元で動かせない。次の main の CI の `openmodelica` ジョブで確かめる。
- CI: 【親が記入】
