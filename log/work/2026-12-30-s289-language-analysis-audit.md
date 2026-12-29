# S289 `language-analysis-audit`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s289-language-analysis-audit` |
| worktree | `.git-worktree/s289-language-analysis-audit` |
| Phase | 本編の掘り下げ資料（言語と道具の監査） |
| セッション文書 | `doc/sessions/S289-language-analysis-audit/` |
| セッション記録 | 親が `log/sessions/` に入れる |
| CI | S289 自身の CI は、マージ後に親が確かめる（【親が記入】マージ後の run の ID） |

## 依頼

言語の資料の `analysis` の 3 ページ（L1-6・L2-10・L2-12）の独立監査。書き手の計算を使わず、確認できた指摘だけを失敗する試験のあとで直す。L3-6 は範囲外（run の数の作り直しだけ）。

## 決めたこと

- 数字は `data/language-analysis-audit-2026-12/indep_analysis.py`（標準ライブラリだけ。`.mo` から読んだ分数の定数、主小行列式、有理数の補間、2 次の公式と Cardano、行列指数、RK4）で測り直した。
- 手元の omc は 3 回起動（`lin`・`cmp`・`cmp2` の群ごと。上限 8 回の内）。ノートの STRICT の omc の呼び出し数（10）と必須の照合は変えていない。
- 新しく読んだ頁は Simulation Runtime Flags だけなので [1340] を 1 つ使った。[1252] の題は OMMatlab の節に直した。
- 字数の上限は L1-6・L2-10 が 4000、L2-12 が 3900。書き手の試験の 3900 を 4000 に直した。
- 既定のまま進めて判断を待つ事項は、解説書の「次回」に 1 件 1 行。

## やったこと

- 指摘 12 件（`doc/audit/2026-12-30-language-analysis-pages.md`）。ページ: L1-6（OMMatlab の文、誤差の範囲と刻みの旗、1.27.2 の行数、`stopTime` を渡さないとき、状態の並び、旗なしの動き、出典の節）、L2-10（-0.01 の文、[1252]）、L2-12（16 組の文、誤字、出典の節の `diffSimulationResults`）。コード: `analysis.py` の `compare_results` の NaN と列の長さ。
- 試験 `tests/test_language_analysis_audit.py`（40 件）を足し、`tests/validation_groups.json` に登録した。書き手の試験 `test_language_analysis.py` の 3 か所と注、`test_language_regress.py` の 2 か所の数を直した。
- 共有の部分: `ci_runs.csv` に run 52568212029 の 1 行と `ci_jobs.csv` に 15 行、`data/language-ci-1272/diag_run52568212029.csv`（115 行）と `provenance.md` の節、`references.md` と `sources-book.json` の [1340]（[1227]・[1252] に check を 1 件、件数の表の一部 152 → 153、合計 795 → 796）、`data/language-regress/` の作り直し（run 59 本、言語の run 18 本）、L3-6 の run の数（18 の run、15 の run の写しが 1985 行）、`doc/sessions/README.md` と `doc/plan/rebuild.md` に 1 行、`doc/yomiyasu/` に 1 件。
- 取得は 4 回（手引き 1.27 の omchelptext・scripting_api・ommatlab・simulationflags。すべて取得できた）。

## 検証

数字は最後に埋める（下の「最後の検査」）。

## 残したこと

- 自動モードの判定で、Bash の呼び出しが 4 件拒否された。どれも、Python を標準入力（heredoc）から渡す形を、別のコマンドの先頭に誤って書いたもの（2 回目までは `add_ci_rows.py` と `sed` の呼び出しの先頭、3 回目と 4 回目も同じ誤り）。やり直さず、ファイルに書いて実行する形にした。
- 1.27.2 では、`linearize` を旗なしで呼ぶ動き、`-deltaXLinearize` の効き、`stopTime` を渡さないときの時刻、`diffSimulationResults` は未実行。
