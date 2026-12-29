# S271 `language-functions-audit`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s271-language-functions-audit` |
| worktree | `.git-worktree/s271-language-functions-audit` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S271-language-functions-audit/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の `arrays` の L2-2「関数の規則」と演習・ノート・モデル 25 本・記録を、書き手とは別に監査する（A）。CI の omc 1.27.2（run 52487171643、main の d731e01）で読めた `FnHoldExt` の値（`Q` の最大差 112.259 W ほか）を、ページ・台帳・ノート・記録に反映する（B）。書き手の試験の合格は根拠にしない。

## 決めたこと

- 数字は、`arrays.py` を使わない厳密解（`data/language-functions-audit-2026-12/indep_fn.py`。区間ごとの閉じた解）で 17 モデルの全部の行を測り直した。ページ・演習の数字はすべて合った。
- 仕様は 12 章・3 章・11 章を原文で取得した（3 回。上限 6、HTTP 200）。本文の 23 の文を `spec_checks.csv` に 1 つずつ照らした。
- `time` を関数で禁じる文は、読んだ節に見つからない（3.6.7 はモデルとブロック、12.2 の禁止の一覧に無い）。「見つからなかった」と書き、禁止が無いとは断定していない。
- `FnRecordCopy` は、omc の不具合とは書かず、形の表（8 形、パラメータと変数）と 11.2.1 の読みとの食い違いを書いた。どの段で落ちるかは未確認。
- `FnHoldExt` の 1.27.2 の `Q` は、`|Q| = C × 4 / 3600 = 111.111 W` という式の形だけを書き、仕組みは【未確認】のまま。次の run のログで値の形を読む行を足した。
- run 52487171643 の写しは、前の写しとの差が 1 行だけだったが、台帳（`ci_runs.csv`・`ci_jobs.csv`）と `data/language-ci-1272/` に足した。
- 字数は 3980（上限 4000）。診断の文面の引用 2 つを表に移し、重複した 1 文を削った。表に移した文面は元から表にある。
- 書き手の試験 2 件は、run の番号の集合に 52487171643 を足し、`time` の【未確認】の断定を事実の文に書き換えた（検査を弱めてはいない）。

## やったこと

- ページ（`l2-2-functions.md`）、台帳 [1200] の読んだ範囲と [1237]・[1238] の追加、`book/references.md`、`_dd_language.py`（`LANG-DIAG` の行 2 つ）。
- 記録 `data/language-functions-audit-2026-12/`、`data/language-ci-1272/diag_run52487171643.csv`（107 行）と `provenance.md`、`ci_runs.csv` に 1 行・`ci_jobs.csv` に 15 行。
- 監査報告 `doc/audit/2026-12-29-language-functions-page.md`（確認できた指摘 5 件）。
- 新しい試験 `tests/test_language_functions_audit.py`（32 件、`validation_groups.json` に登録）。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、CI の写しだけを読んだ（1.27.2。手元に無い）を分ける。

- 新しい試験 32 件、書き手の `test_language_arrays_l22` 45 件。main（336121cf）を取り込んだあと、`test_language_functions_audit`・`test_language_arrays_l22`・`test_ci_run_numbers`・`test_references_status`・`test_entry_docs_counts`・`test_deep_dive_shape`・`test_cards`・`test_marimo_prose_numbers`・`test_marimo_dd_language` の合計 202 件が通った。
- `test_references_status` は main の件数（一部 125、合計 768）に S271 の 2 件を足して、一部 127・合計 770 に直した。
- ノートの STRICT（`dd_language_arrays.py`、手元の omc 1.28.0-dev.beta.2、`.venv-marimo`）: 終了コード 0（265 秒）。`LANG-DIAG|FnRecordCopy|rows: 62, G: 14, Gt: 14 …` が出た（手元の版の値で、1.27.2 の値ではない）。
- `check_docs.py`: リンク切れ 0（相対リンク 2360 件、文書 1107 件）。`validate_repository.py`: 0 件。`build_figures.py --check`: 差分 0・誤り 0（707 ファイル、main 取り込み前）。
- ページの字数: 3980（上限 4000）。
- ステージした差分の漏洩検査: 該当 0 件（検査の語を書いた試験の 1 行とスクリプトの正規表現 1 行を除く）。コミットの作者は noreply。
- 全 core（`scripts/validate_all.py`、main の 336121cf を取り込んだあと）: 3311 件、失敗 0（1836 秒）。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と build）: 238 ページ、`tests/test_site_build.py` 18 件が通った。`marimo check src/marimo/dd_language_arrays.py`: 終了コード 0。
- CI: S271 自身の CI は、マージ後に親が確かめる。run の ID: 親が記入。
- 親の確認（2026-12-29、統合の前）: ページの差分の全部と、`_dd_language.py`・書き手の試験の差分を読んだ。ページの 1.27.2 の値（242 行、`T` の最大誤差 7.1e-15、`Q` の最大誤差 112.259、最小 −111.111・最大 111.111、厳密解 1.148〜62.69）は、親が取っておいた run 52487171643 の `openmodelica` ジョブのログの行と同じ。C × 4 / 3600 = 1e5 × 4 / 3600 = 111.111 を計算し直して合った（T = 20 + 2 erf(…) の幅は 18〜22 の 4）。足された `print` の 2 つの関数は、列が在ることを確かめた枝の中（`_l22_observe_hold`）と、結果が無い・列が無い場合を先に分ける形（`_l22_print_record_copy`）で、照合の件数を変えない。書き手の試験の 2 件の書き換え（run の番号の集合に 1 つ足す、`time` の【未確認】を「禁じる文は見つからなかった」に）は、ページの直しに合わせたもので、検査を弱めていない。台帳は [1200] の読んだ節に 12.8 の `GenerateEvents` を足し、新規は [1237]・[1238] の 2 件。`references.md` の件数（一部 127・合計 770）は `test_references_status` が通る。字数は 3980。写しの csv にランナーのパスは無い。親が回した試験: `test_ci_run_numbers`・`test_language_arrays_l22`・`test_language_functions_audit`・`test_language_arrays`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_cards` は OK。独立の計算（17 モデル）、仕様との突き合わせ 23 文、手元の実験（事象の数、record の 8 つの書き方、導関数の作られ方、ベクトル化）は、ワーカーの報告のままで親は確かめていない。core の全体はワーカーが main 336121cf を取り込んだあとに回した（3311 件、失敗 0）。足した `print` は 1.27.2 で未実行で、統合の run で初めて動く。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 取りこぼし・逸脱

- 実行した禁止の形: Python を標準入力から渡す空の heredoc を 2 回、誤って発行した（何も実行されず、拒否もされなかった）。
- 取得した仕様は 3 回（上限 6）。ブラウザの確認は、ノートを変えず補助の `_dd_language.py` だけを変えたので、していない。

## 残したこと

- 次の main の CI のログの `LANG-DIAG|FnHoldExt|Q rows:`・`Q samples`・`max |C der(T) - Q|` と `LANG-DIAG|FnRecordCopy|rows:` で、1.27.2 の `Q` の作られ方と `G` を読む（親）。
- 大きさの違う配列のベクトル化の受理と `FnUnset` の無診断は、ページに書いていない（監査報告に記録）。
- run 52490696887 のログも `FnHoldExt` は同じ値（親の連絡による。写しは取っていない）。
