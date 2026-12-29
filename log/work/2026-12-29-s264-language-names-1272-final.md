# S264 `language-names-1272-final`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s264-language-names-1272-final` |
| worktree | `.git-worktree/s264-language-names-1272-final` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S264-language-names-1272-final/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。S257 を入れた CI（omc 1.27.2）で `openmodelica` ジョブが 1 件だけ落ちた（76 件中 1 件）。`BrokenFinalRedeclare.Use` を「結果が出ない」と要求したが、1.27.2 は `final replaceable` の部品への `redeclare` を止めず、検査（checkModel）の出力に診断が無く、結果が出た（`simulate` の messages はログに出ないので、警告が出たかは分からない）。小さく速く直し、同じ run で分かった 1.27.2 の結果をページに書く。

## 決めたこと

- `BrokenFinalRedeclare.Use` を、必須の「結果が出ない」の一覧（`BROKEN`、10 本）から、版で変わる形（`BROKEN_VERSION_DEPENDENT`）に移した。`BROKEN_ANY`（11 本）は記録の照合・ノートの表・更新用スクリプトが使う。
- 結果が出たときの `room.T` の最後の値は、記録だけして落とさない（置換が効いたのか、無視されたのかが分からないため）。照合の総数は 76 のまま。
- 教材に run の番号を書かないことにした。`ci_runs.csv`・`ci_jobs.csv` には足さない。
- ユーザーの判断が要る事項は、解説書の「次回」に 2 件（既定で進めた）。

## やったこと

- 変えた: `src/Python/language/names.py`、`src/marimo/_dd_language.py`（`names` の節だけ）、`src/marimo/dd_language_names.py`（地の文と表の行と選択肢）、`src/Modelica/language-experiments/names/refresh_names.py`（診断を残すモデルの一覧）、`tests/test_language_names.py`（直す前に 9 件が落ちる試験を足した）、`tests/test_language_arrays_l12_l21.py`（台帳の番号の上限の行を、S255 の 2 ページが引いた番号の照合に）、L2-3・L2-4（数値例と出典の 1.27.2 の文）、`book/deep-dive/README.md`（落とし穴に 1 行）。
- 新しく作った: セッション文書（鍵の語の 1.27.2 での在る・無いの表は解説書の 3 節）、yomiyasu の記録。
- 変えていない: `omc_run.py`、演習（`final` の `redeclare` を言い切った所は無かった）、用語集（`final` の項は仕様どおりで版に依らない）。

## 検証

手元の omc は 1.28.0-dev.beta.2（1.27.2 はこの機械にない）。1.27.2 の事実は CI の run のログの `LANG-DIAG|` の行から取った。

- 試験: 関連 13 モジュール 362 件が OK（`test_language_names` 58 件、`test_marimo_dd_language`、`test_marimo_prose_numbers`、`test_deep_dive_shape`、`test_entry_docs_counts`、`test_ci_run_numbers`、`test_references_status`、`test_language_arrays_l12_l21`、`test_book_commands`、`test_language_diag`、`test_language_arrays`、`test_curriculum_gaps`、`test_fix_propagation_notebooks`）。`tests.marimo_strict` 7 件が OK。直す前の `test_language_names` は 58 件中 9 件（失敗 7・エラー 2）が落ちた。
- ノートの STRICT（`MODELICALEARNING_STRICT_OMC=1`）: rc 0、照合は STRICT 67 件・版で変わる形 9 件の計 76 件で不一致 0、`LANG-DIAG` の行 646。
- `marimo check`: 0 件。ブラウザ（`marimo_browser_check.py`）: ノート 1 本、部品 3、変化を確かめた 3、不具合 0（ボタンで 76 件を照合し不一致 0、約 140 秒）。
- サイト: ビルド 234 ページ、`tests/test_site_build.py` 18 件が OK。
- 字数: L2-3 が 3122、L2-4 が 4000（余地 0）。
- CI の run: S264 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: `names.py`・`_dd_language.py` の差分（`BrokenFinalRedeclare.Use` だけが「結果が出ない」の必須から外れ、ほかの壊した 10 本は必須のまま）、`test_language_arrays_l12_l21.py` の 1 行（常に真だった検査が、題で 2 件を数える形になった）、L2-4 の足された行を読んだ。ページは新しい run の番号を引いていない。親が回した試験: `test_ci_run_numbers`・`test_language_names`・`test_language_arrays_l12_l21`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_language_diag_audit` は OK。字数は 3122・3995。**足された照合（結果が出たときの `room.T` の最後の値）は常に通る形で、値は CI のログに出ない**ので、次の run でも「1.27.2 が置換を効かせたのか無視したのか」は読めない（`LANG-DIAG` に値を出す 1 行が要る。`names` の監査に回す）。鍵の語の在る・無いの表、試験の中身は読んでいない。core の全体は手元で回していない（CI に回す）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
- 通っていない・未実行: 1.27.2 での再実行（次の run を待つ）。core の全体（`validate_all.py`）は回していない（CI に回す）。

## 残したこと

- 次の CI の run のログで、`BrokenFinalRedeclare.Use` の `room.T` の最後の値を読む（置換が効いたのか、無視されたのか）。
- `names` の残りは L2-6。
