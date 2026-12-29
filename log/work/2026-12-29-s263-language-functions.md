# S263 `language-functions`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s263-language-functions` |
| worktree | `.git-worktree/s263-language-functions` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S263-language-functions/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。言語の資料の `arrays` の持ち分の最後、L2-2「関数の規則」を書く。出典は [1200]〜[1206]（使ったのは [1200] の 1 件、取得 1 回）。途中で親から 2 つの連絡: (1) CI の run 52459529997（omc 1.27.2）で S257 の `final` の置換が通ったので、「結果が出ない」を必須にするのは構文・宣言のない名前・型の不一致だけにし、規則の違反は版で変わる形に入れる。(2) 1.27.2 の csv は状態の微分の式に使われた変数の列も持つ。

## 決めたこと

- 必須は 4 モデルの状態の応答 7 本（`FnWallG` の `T3`・`T2`、`FnRecord` の `T`・`Tt`、`FnDefaults` の `pDefault`・`pNamed`・`pFull`、`FnInterp` の `T`）、式・変数の数（3 モデル）、`BrokenFnType` の「結果が出ない」だけ。ほかの 20 モデル（良い 13、壊した 7）は、結果が出たときだけ値を見る。
- 圧力の誤差は相対（絶対誤差が 1e-6 Pa ほど出るため）。許容は状態 1e-7（1000 × Tolerance）。
- `half := lay; half.d := …` が効かなかった（`FnRecordCopy`）ので、STRICT の `FnRecord` は生成関数で書き、書き換えの形は別モデルにして原因は【未確認】とした。
- 既存の試験が全モデルに `Tolerance = 1e-10` を求めるので、壊した 8 モデルと `FnUnset`・`WarnFnImpure` の許容を 1e-8 から 1e-10 にそろえた（診断の文は変わらない）。
- 出典 [1200] は参照台帳（一部 114 → 115、合計 760 → 761）と `sources-book.json` に足した。
- コミットの件名の「22 models」は数え違いで、足したモデルは 25 本（履歴は書き換えない）。
- CI の run: S263 自身の CI は、マージ後に親が確かめる。S263 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: ページの前半（関数に書けるもの〜既定値）と `FnWallG.mo` を読み、熱抵抗 0.0714 + 0.125 + 0.4167 = 0.6131 から G = 1.631、2 層で 5.091、時定数 2e4 / G = 12262 s・3929 s、record の G = 14・C = 188160・時定数 13440 s と半分の厚さの 28・94080・3360 s を手で計算し直して合った。ページのコード片は `.mo` と同じ。既存のファイルで変わったのは試験の固定の一覧（モデルの名前、演習の問の番号、`dd.guarded` の数 5 → 7）だけで、既存のモデル・記録は変わっていない。台帳は [1200] の 1 件が新規。親が回した試験: `test_ci_run_numbers`・`test_language_arrays_l22`・`test_language_arrays`・`test_language_arrays_l12_l21`・`test_language_arrays_audit`・`test_marimo_dd_language`・`test_entry_docs_counts` は OK。ページの後半（表を読む関数・ベクトル化・微分）、試験 37 件、ノートの中身は読んでいない。壊した 8 本と `FnUnset`・`WarnFnImpure` は `Tolerance` を変えたあと記録を作り直していない（ワーカーの報告。ページはその値を引いていない）。最初のコミットの件名の「22 models」は 25 の数え違い（履歴は書き換えない）。core の全体はワーカーが最後の取り込みのあとに回した（PASS 3130）。STRICT が必須にするのは 4 モデルの状態と式の数、`BrokenFnType` が結果を出さないことで、どれも 1.27.2 で未実行（この統合の run で初めて動く）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## やったこと

- 新しく作った: ページ `l2-2-functions.md`（本文 3941 字、`prose_chars`）、モデル 25 本と `refresh_arrays_l22.py`（`src/Modelica/language-experiments/arrays/`）、記録 `data/language-arrays/l22_*`・`provenance_s263.json`、`tests/test_language_arrays_l22.py`（37 件）、演習 3 問（`exercises/arrays.md` は 9 → 12 問）、用語 6 件、出典 [1200]。
- 変えた: `src/Python/language/arrays.py`（末尾に L2-2）、`src/marimo/_dd_language.py`（`arrays` の節の末尾に L2-2）、`src/marimo/dd_language_arrays.py`（節 4 つと STRICT の 2 呼び出し。ノートの本数は変わらない）、`tests/test_language_arrays.py`・`test_language_arrays_l12_l21.py`・`test_marimo_dd_language.py`・`validation_groups.json`、入口の文書の数（書いたページ 10、サイト 235 ページ）、`coverage.csv` の L03 を「有」に。

## 検証

手元の omc は 1.28.0-dev.beta.2。1.27.2 は未実行（CI は main に入ったあとの run）。

- 記録の生成: `refresh_arrays_l22.py`（25 モデル、method は `dassl` を明示）。
- 厳密な量: 壁の最大誤差 1.1e-10 K・1.1e-9 K、record 9.2e-11 K・1.2e-9 K、圧力の相対誤差 4.5e-10、折れ線 8.1e-10 K、ベクトル化 4.2e-10、微分の 6 形の Q の最大誤差 3.6e-14 W 以下。
- 試験: `test_language_arrays_l22` 37 件、`test_language_arrays` 33 件、`test_language_arrays_l12_l21`、`test_marimo_dd_language`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`・`test_curriculum_gaps`・`test_references_status`・`test_book_commands`・`test_ci_run_numbers`・`test_language_events` を足した合計で 315 件 OK（最後の merge のあと）。
- ノートの STRICT（`MODELICALEARNING_STRICT_OMC=1`）: 手元で 4 分 48 秒、終了コード 0。`marimo check` 0 件。
- ブラウザ（`marimo_browser_check.py`）: ノート 1 本、部品 12、変化を確かめた 12、不具合 0（ボタンは 259.1 秒、193 件の量・不一致 0）。
- サイト: `npm run build` 235 ページ、`test_site_build` 18 件 OK。`validate_repository` 0 件、`check_docs`（切れ 0 件）、`build_figures --check`（差 0）、`build_slides`（差 0）。
- yomiyasu: 短い主題のあとの読点を 7 か所外した（lint 14 → 9 件）。
- main を 2 回取り込んだ（b81c816 = S260・S262 の統合、a26de6c = S264）。1 回目の衝突は入口の文書の数・用語集・索引・`rebuild.md`・`yomiyasu/README.md`、2 回目は `handoff/manifest.json`（main 側に取り、作り直した）。台帳の項目の題に `language L1-2`・`language L2-1` を入れない（S264 の試験）ので、題は `language L2-2`。
- core 全体（`validate_all.py`、2 回目の merge と manifest のあと）: PASS=3130、FAIL=0、SKIP=0（30 分 50 秒）。a26de6c の取り込みの前に回しかけた 1 回は、止めて（自分の PID）回し直した。
- 通っていない・未実行: 1.27.2 での実行。`smoothOrder`・`impure` の実験。fmi・ssp・protocols・lang の任意群。

## 残したこと

- 1.27.2 の STRICT と `LANG-DIAG` の行の確認（親）。
- record の 1 要素の書き換えが効かない原因は【未確認】。
- 外部関数を書く側は L3-3。
