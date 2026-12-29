# S289 `language-analysis-audit`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s289-language-analysis-audit` |
| worktree | `.git-worktree/s289-language-analysis-audit` |
| Phase | 本編の掘り下げ資料（言語と道具の監査） |
| セッション文書 | `doc/sessions/S289-language-analysis-audit/` |
| セッション記録 | 親が `log/sessions/` に入れる |
| CI | S289 自身の CI は、マージ後に親が確かめる（S289 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）マージ後の run の ID） |
- 親の確認（2026-12-30、統合の前）: `analysis.py`・`_dd_language.py`（注の 1 行だけ）・`tests/test_language_analysis.py` の差分の全部、L2-10・L2-12 の直した行を読んだ。**指摘 7 を親が計算し直した**: `LinLoopPID` の A から特性方程式は s³ + 0.0137 s² + 7.6e-6 s + 6e-9 で、根は −0.013157 と −2.7149e-4 ± 6.1832e-4 j（ページと同じ）。速い根 −0.0132 は −1/Tf = −0.01 より 32 % 左で、「−0.01 に近い」は言い過ぎだった。直した「より左（−0.0132）」は合う。`compare_results` の直し（NaN と数の差を無限大にする、列の長さが時刻と違えば ValueError）は、失敗を黙って通していた 2 つの形を止めるもので、既存の呼び出しの値は変わらない（関わる試験が通る）。書き手の試験の変更は、字数の上限（L1-6・L2-10 の 3900 → 4000。系列の上限）、古い文面の針の差し替え、ページから消した A の値を記録で確かめる形への変更で、見張りを弱めたものは無い。ノートの STRICT の omc の回数（10）と必須の照合は変わっていない。台帳は 763 件がそのままで [1340] が 1 件、[1227]・[1252] に取得を 1 つずつ。字数は L1-6 3983（余り 17 字）・L2-10 3320・L2-12 3886（余り 14 字）・L3-6 3437。親が回した試験: `test_language_analysis_audit`・`test_language_analysis`・`test_language_regress`・`test_marimo_dd_language`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_references_status`・`test_tooling` は 288 件 OK。core の全体は、ワーカーが main bf2279aa の取り込みの**前**に PASS 3946・FAIL 0・SKIP 0（取り込みのあとは回していない。CI に回す）。L1-6 の差分、監査の文書、独立の計算 `indep_analysis.py`、手元の実験の記録（`-deltaXLinearize` で誤差が動くこと、`diffSimulationResults` の戻り値）、試験 40 件の中身は読んでいない。ワーカーの逸脱（標準入力の Python を 4 回打ち、4 回とも自動モードに拒否された）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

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

main は bf2279aa（S288 が入ったあと）を取り込み、衝突（`ci_runs.csv`・`ci_jobs.csv`・`ci_copies.csv`・`provenance.md`・台帳・参照・索引・計画・L3-6・`test_language_regress.py`）を、両方残す形で解いた。`sources-book.json` は main の版に [1340] と 2 件の check を足し直した。

- core 全体（`scripts/validate_all.py`）: 3946 件 PASS、FAIL 0、SKIP 0（約 24 分）。取り込み前の木で 1 回だけ回した。取り込み後は、同じ群の関係する試験を選んで回した（下）。
- 取り込み後: `test_language_analysis_audit`・`test_language_analysis`・`test_language_regress`・`test_references_status`・`test_deep_dive_shape`・`test_ci_run_numbers`・`test_entry_docs_counts`・`test_curriculum_gaps`・`test_language_diag`・`test_language_names`・`test_language_names_audit` で 432 件 OK。`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_language_media` で 97 件 OK。
- `check_docs.py`: 文書 1183 件 / 相対リンク 2478 件 / 切れ 0 件。`validate_repository.py`: 0 件。`build_figures.py --check`: 67 モジュール、710 ファイル、差 0、誤り 0。サイト: `npm run build` と `tests.test_site_build` 18 件 OK（取り込み前にも `npm ci` から実行）。
- L3-6 の数の作り直し（`refresh_regress.py`）: ci_runs 60 本、言語の run 19 本、写し 16 ファイル 2063 行。ページと `test_language_regress.py` の等号を直した（S288 の値は 18 の run・15 の写し・1948 行）。S290 が先に main に入ったときは、その数に足す。
- ページの字数（`prose_chars`）: L1-6 3986、L2-10 3320、L2-12 3886。
- ノート: `_dd_language.py` はコメント 1 行だけ。omc のセルの呼び出し数と必須の照合は変えていない。marimo の `check` とブラウザの検査は走らせていない（ノートの中身は同じ）。
- 手元の omc: 起動 3 回（`omc_probes.py` の `lin`・`cmp`・`cmp2`）。omc 1.27.2 は未実行。
- 漏洩検査: 追加の差分に、絶対パス・メール・トークンの語は、試験の文字列（`/home/` の検出）と `omc_probes.py` の伏せ字の正規表現のほかに無い。`git log main..HEAD --format=%ae` は noreply だけ。無視されたファイルは、キャッシュと `.venv`・`node_modules` だけ。

## 残したこと

- 自動モードの判定で、Bash の呼び出しが 4 件拒否された。どれも、Python を標準入力（heredoc）から渡す形を、別のコマンドの先頭に誤って書いたもの（2 回目までは `add_ci_rows.py` と `sed` の呼び出しの先頭、3 回目と 4 回目も同じ誤り）。やり直さず、ファイルに書いて実行する形にした。
- 1.27.2 では、`linearize` を旗なしで呼ぶ動き、`-deltaXLinearize` の効き、`stopTime` を渡さないときの時刻、`diffSimulationResults` は未実行。
