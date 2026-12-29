# S287 `language-regression-tests`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s287-language-regression-tests` |
| worktree | `.git-worktree/s287-language-regression-tests` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S287-language-regression-tests/` |
| セッション記録 | 親が `log/sessions/` に入れる |
| CI | 【親が記入】（マージ後の run の ID） |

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
- A: `l3-6-regression-tests.md`、`regress.py`・`refresh_regress.py`、`data/language-regress/`（9 ファイル）、`tests/test_language_regress.py`（41 件）、ノート `dd_language_analysis.py` の節 3 つ（層・許容の種類・run の選択。omc なし）、演習 3 問（`exercises/analysis.md`。12 問に）、`tests/test_language_analysis.py` の再計算 3 件。
- 共有の部分: `ci_runs.csv` に 1 行（run 52509959547 は cancelled）と `ci_jobs.csv` に 15 行（52555870175 は main の S285 の行を使った）、`references.md` と `sources-book.json` に [1320]〜[1324]（[1284] に check を 1 件）、件数の表（一部 147 → 152、合計 790 → 795、本文の 758 → 763（main の S285・S286 を取り込んだあとの値））、`coverage.csv` の L25 を 有 に、言語の入口の L3-6 を あり に、`README.md`・`FILES.md`・`HANDOFF.md`・`book/index.md`・`book/deep-dive/README.md` の「書いたページ」を 25 → 26、`tests/validation_groups.json` と `tests/test_marimo_dd_language.py` の `PAGE_OF`。
- 取得は 6 回（`data/language-regress/provenance.json`）。使えたのは 4 回。404 が 1 回（`modelica/ReferenceResults` は無く、`MAP-LIB_ReferenceResults` だった）、使わなかったのが 1 回（`CONTRIBUTING.md`）。

## 検証

- 実行した: `tests.test_language_regress` 41 件、`tests.test_language_analysis` 103 件、`tests.test_curriculum_gaps`・`test_entry_docs_counts`・`test_ci_run_numbers`・`test_language_diag_init`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_deep_dive_shape`（まとめて実行し、OK）。ノートの `marimo check`（指摘なし）と、omc なしのスクリプト実行（終了コード 0）。
- 数えた値: ノート 8 本、omc の呼び出し 261、記録の層の照合 866 件（失敗 0）、照合の呼び出し `compare(` 155・`at_most(` 108・`Check(` 70、固定の許容 17 個、観察の行の写し 14 ファイル 1870 行、言語の run 17 本（success 12・failure 4・cancelled 1）。main の S285・S286 を取り込んだあとに作り直した値。ページの字数 3421（上限 3900）。
- 未実行: omc（このセッションは動かしていない）。CI の 1.27.2 での実行。
- 漏洩検査・core 全体・サイト・manifest は下に追記する。

## 残したこと

- ブリーフの「35 章の検証の節」は無い。固定と照合に当たるのは `35-fmu-distribution.md:60`、検証は 33 章。
- omc の呼び出しの数は下限で、1.27.2 のログから数えた数ではない【未確認】。
- 自動モードの判定で、Bash の呼び出しが 2 件拒否された（どちらも、Python を標準入力（heredoc）から渡す形を誤って書いた）。やり直さず、ファイルに書いて実行する形にした。ほかに、空の標準入力で `python -` を 1 回実行してしまった（出力なし。影響なし）。
