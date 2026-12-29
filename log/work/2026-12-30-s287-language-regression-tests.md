# S287 `language-regression-tests`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s287-language-regression-tests` |
| worktree | `.git-worktree/s287-language-regression-tests` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S287-language-regression-tests/` |
| セッション記録 | 親が `log/sessions/` に入れる |
| CI | S287 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）（マージ後の run の ID） |
- 親の確認（2026-12-30、統合の前）: L1-5 の差分、`_dd_language.py` の差分（冒頭のコメントだけ）、`tests/test_language_diag_init.py` の差分、L3-6 の「層」「許容」「照合の数」の段落、記録 `notebooks.csv`・`ledger.csv` を読んだ。**run の台帳の数を親が別に数え直した**: `ci_runs.csv` は 58 本（success 41・failure 14・cancelled 3）、言語の写しが始まった run 以後は 17 本（success 12・failure 4・cancelled 1。success でない 5 本はどれも `openmodelica` ジョブで、`precice` は依存で skipped）で、記録 `ledger.csv` と同じ。ノートの omc の呼び出しの合計 10 + 83 + 19 + 38 + 34 + 36 + 0 + 41 = 261 はページと同じ。L1-5 の反例は監査の記録 `omc_probes.json` の `count/few_twice_on_TA`（`has_result: true` で、診断に `Error: Initialization problem is structural singular.`）に在る。L1-5 の字数の上限の変更（3995 → 4000）は系列の上限まで。台帳は 753 件がそのままで 5 件（[1320]〜[1324]）と [1284] に取得 1 つ。字数は L3-6 3437。親が回した試験: `test_language_regress`・`test_language_analysis`・`test_language_diag_init`・`test_language_diag_init_audit`・`test_marimo_dd_language`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_references_status`・`test_curriculum_gaps`・`test_tooling` は 377 件 OK。core の全体はワーカーが main 81ecd043 を取り込んだあとに PASS 3906・FAIL 0・SKIP 0。**このページの数字の試験は、今の木を数え直して記録と比べる**（減ると落ち、増えるのは通す。固定の許容の定数は名前と値が同じことを見るので、ほかのセッションが `*_TOL` の定数を足すと落ちる）。後から入るセッションは、取り込みのあとに `refresh_regress.py` を回してページの数字を揃える必要が在る。L3-6 のほかの段落（外のライブラリの回帰試験、Buildings の参照ファイルの数 1874）、数える部品 `regress.py` の中身、試験 41 件の中身、演習は読んでいない。ワーカーの逸脱（標準入力の Python を 3 回拒否され、空の 1 回は通った）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 依頼

言語の資料の持ち分 `analysis` で、(A) L3-6「回帰試験の仕組み」を書く（外の回帰試験の考え方を 6 回までの取得で読み、この教材の CI の 3 つの層をリポジトリから数える。読むだけ・omc は動かさない）、(B) 小さな直し 2 件（B-1: L1-5 の `Error:` の言い切り、B-2: `_dd_language.py` のヘッダの「10 倍ほど」）。

## 決めたこと

- 数は `src/Python/language/regress.py`（標準ライブラリだけ）が数え、`refresh_regress.py` が `data/language-regress/` に書く。ノートごとの omc の呼び出しは、omc のセルが呼ぶ関数を結果を出さない代役の omc で動かして数えた下限（`analysis` 10 と `data` 12 は既存の試験の数と合った）。
- 試験は、ページの数字と記録、記録と今の木を照合する。数え直した値は記録以上なら通す（他のセッションが main を進めると増える）。減るのは落とす。
- 許容は一律の `SAFETY` 倍と書かず、固定の定数 17 個を種類別に数えた。
- 既定のまま進めて判断を待つ事項は、解説書の「次回」に 1 件 1 行。

## やったこと

- B-1（コミット 20fda7d4）: L1-5 の文を「`Error:` が出ると、初期条件の `Error:`（手元の版）を除き結果は出ません」に直した。反例は `data/language-diag-init-audit-2026-12/omc_probes.json` の `count/few_twice_on_TA`（`Error:` が出て結果も出る。omc は手元の 1.28.0-dev.beta.2）。1.27.2 では未確認。字数が 3998 になるので `tests/test_language_diag_init.py` の上限を 3995 から 4000 に上げた。
- B-2（同じコミット）: `_dd_language.py` のヘッダのコメントだけ。「10 倍ほど」が当たるのは L2-10 の応答（7.9〜28 倍）と配列の壁（0.8〜8 倍）で、放射の室（250〜768 倍）と L2-12 の 4 通り（37〜214 倍）には当たらないと書いた。
- A: `l3-6-regression-tests.md`、`regress.py`・`refresh_regress.py`、`data/language-regress/`（8 ファイル）、`tests/test_language_regress.py`（41 件）、ノート `dd_language_analysis.py` の節 3 つ（層・許容の種類・run の選択。omc なし）、演習 3 問（`exercises/analysis.md`。12 問に）、`tests/test_language_analysis.py` の再計算 3 件。
- 共有の部分: `ci_runs.csv` に 1 行（run 52509959547 は cancelled）と `ci_jobs.csv` に 15 行（52555870175 は main の S285 の行を使った）、`references.md` と `sources-book.json` に [1320]〜[1324]（[1284] に check を 1 件）、件数の表（一部 147 → 152、合計 790 → 795、本文の 758 → 763（main の S285・S286 を取り込んだあとの値））、`coverage.csv` の L25 を 有 に、言語の入口の L3-6 を あり に、`README.md`・`FILES.md`・`HANDOFF.md`・`book/index.md`・`book/deep-dive/README.md` の「書いたページ」を 25 → 26、`tests/validation_groups.json` と `tests/test_marimo_dd_language.py` の `PAGE_OF`。
- 取得は 6 回（`data/language-regress/provenance.json`）。使えたのは 4 回。404 が 1 回（`modelica/ReferenceResults` は無く、`MAP-LIB_ReferenceResults` だった）、使わなかったのが 1 回（`CONTRIBUTING.md`）。

## 検証

main は 81ecd043（S285・S286 が入ったあと）を取り込み、記録を作り直した（`refresh_regress.py`）。以下はその取り込み後の木で実行した値。

- core 全体（`scripts/validate_all.py`）: 3906 件 PASS、FAIL 0、SKIP 0（約 1458 秒）。取り込み前の木で 2 回起動し、main が進んだので、自分で起動した処理を task の ID で止めた。
- `tests.test_language_regress` 41 件、`tests.test_language_analysis`（演習 12 問を含む）・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_ci_run_numbers`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_deep_dive_shape` を合わせて 262 件。取り込みの直後は、固定の許容の定数 2 つ（`BL_TOL_COMPLEX`・`BL_TOL_P`）が `TOL_KINDS` に無く 3 件落ち、表に足して作り直して通した。
- `check_docs.py`: 文書 1174 件 / 相対リンク 2465 件 / 切れ 0 件。`validate_repository.py`: 0 件。
- サイト: `npm ci` と `npm run build`（255 ページ）、`tests.test_site_build` 18 件 OK。
- `build_figures.py --check`: 67 モジュール、710 ファイル、差 0、誤り 0（取り込み後）。
- ノート: `marimo check`（指摘なし）、omc なしのスクリプト実行（終了コード 0）、ブラウザ（`marimo_browser_check.py --skip-label omc`）で部品 11、変化を確かめた 10、押さなかった 1（omc のボタン）、不具合 0。三つとも取り込み後に再実行した（結果は同じ）。
- ページの字数: L3-6 は 3421（上限 3900）、L1-5 は 3998（上限 4000）。
- 数えた値（取り込み後）: ノート 8 本、omc の呼び出し 261、記録の層の照合 866 件（失敗 0）、`compare(` 155・`at_most(` 108・`Check(` 70、固定の許容 17 個（絶対 11・時刻 4・相対 2）、観察の行の写し 14 ファイル 1870 行、言語の run 17 本（success 12・failure 4・cancelled 1）。
- 未実行: omc（このセッションは動かしていない）、CI の 1.27.2 での実行、`mise run lang:test` などの任意群。
- 漏洩検査: ステージした差分に、絶対パス・メール・トークンの語は、試験の文字列（`/home/` の検出）のほかに無い。`git log main..HEAD --format=%ae` は noreply だけ。

## 残したこと

- ブリーフの「35 章の検証の節」は無い。固定と照合に当たるのは `35-fmu-distribution.md:60`、検証は 33 章。
- omc の呼び出しの数は下限で、1.27.2 のログから数えた数ではない【未確認】。
- 自動モードの判定で、Bash の呼び出しが 2 件拒否された（どちらも、Python を標準入力（heredoc）から渡す形を誤って書いた）。やり直さず、ファイルに書いて実行する形にした。ほかに、空の標準入力で `python -` を 1 回実行してしまった（出力なし。影響なし）。
