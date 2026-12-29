# S256 `language-diag-first`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s256-language-diag-first` |
| worktree | `.git-worktree/s256-language-diag-first` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S256-language-diag-first/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。言語の資料の diag の持ち分のうち、L1-5「エラーと警告の読み方と最小例への縮小」と L2-8「式の過不足と構造的特異」を、S249 の部品に乗せて書く。ページごとに 1 コミット（できなければ 1 ページ目だけ）、出典は [1160]〜[1169]。S257（names）が並行。

## 決めたこと

- 厳密に決まる量（式と変数の数・指数の厳密解・2 室の定常・式と未知数の対応の最大マッチング・`connect` の熱流）だけを CI で要求する。許容は `Tolerance`（1e-10）の 1000 倍の 1e-7。診断の文面は照合しない。
- 版で結果が変わりうる形（`BrokenAssert`・`WarnStart`）は、結果が出たときだけ値を見る。
- `omc_run.py` の返り値に `stages`（load・check・sim）を足した。既存の `diag`・`check_text` は変えていない。
- ブリーフの 2 ページは 1 つのコミットにまとめた（同じモデル・記録・試験・ノートを共有し、分けると途中の状態が試験を通らないため）。
- 教材が引ける CI の run は 52433045849 だけ。その行を `data/ci-run-numbers-2026-12/` に足し、既存 4 モデルの 1.27.2 の診断の写しを `data/language-ci-1272/` に置いた。新しい 19 モデルの 1.27.2 の文面は【未確認】。
- 親の連絡（S258）を取り込んだ: 結果の列は `last_values`・`need_columns` で読み、STRICT の節は `guarded` で包む。要求する値は状態か、式から決まる変数にした。
- CI の run: S256 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: ページ L2-8 の全文と L1-5 の本文を読んだ。`SingSquare`・`SingMany`・`Grow3` の対応表から最大マッチング（3、4、2）と割り当てられない式・未知数の候補を手で数え直し、ページと合った。`BrokenAssert` の 14 行（0〜2600 s、200 s 刻み）を数え直した。版の比較の表の 1.27.2 の 6 つの文面を、親が run 52433045849 のログから取っておいた行と突き合わせた（在る 4 つは在り、「無い」と書いた 2 つは無い）。`tests.test_ci_run_numbers` は OK。台帳は [1160] が新規、[1155]・[1158] に確認の行が足されただけ。`omc_run.py` の差分（返り値に `stages` を足す 6 行）を読んだ。写しの記録の 2 行に clang のコマンドの先頭（途中で切れている。`/usr/bin/../include` だけで、利用者の情報は無い）が在る。新しい 19 モデルは 1.27.2 で未実行で、統合の後の run で初めて動く。`diag.py`・試験 84 件・ノートの中身は読んでいない。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## やったこと

- 新しく作った: ページ 2（`l1-5-read-diagnostics.md` 本文 3718 字、`l2-8-singular-systems.md` 3008 字）、モデル 19 本と `refresh_language_diag.py`（`src/Modelica/language-experiments/diag/`）、`src/Python/language/diag.py`（最大マッチング・候補・厳密解）、記録 `data/language-diag/`、1.27.2 の写し `data/language-ci-1272/`、試験 `tests/test_language_diag.py`、演習 `exercises/diag.md`（6 問）、ノート `src/marimo/dd_language_diag.py`、yomiyasu の記録、セッション文書。
- 変えた: `src/Python/language/omc_run.py`（`stages` を足した）、`src/marimo/_dd_language.py`（末尾に diag の節）、`tests/test_marimo_dd_language.py`（`PAGE_OF` と、ノートごとの STRICT の呼び出し `LIVE_CALL`）、入口・用語集・出典・台帳（L23・D02 を「有」、[1160] を足し、[1155]・[1158] に確認の行）、ノートと書いたページの数の文書（79 → 80、43 → 44、書いたページ 3 → 5）と、その数を持つ試験の 3 か所。
- main（335b9c6、S258）を取り込み、`doc/plan/rebuild.md` と `doc/sessions/README.md` の 2 か所の衝突は両方を残して解いた。

## 検証

手元の omc は 1.28.0-dev.beta.2（1.27.2 はこの機械にない。CI は main に入ったあとの run）。

- 記録の生成: `refresh_language_diag.py` を 2 回実行。式と変数の数は、16 モデル（数が出るもの）すべてで `diag.py` の対応表の数と一致。
- 厳密な量: `Grow1` の厳密解との最大誤差 4.77e-9 K、`WarnStart`（初期値 3）3.80e-9 K、`BrokenAssert` の最後の時刻 2600 s（厳密解 2600）、`SingFixed` の `QA` = 400・`QB` = 500、`ConnOk` の壁の熱流 ±800、`ConnForgot` の熱流はすべて 0。最大マッチング: `SingSquare` 3（式 4）、`ConnDoubleFix` 9（式 10）。
- 試験: `test_language_diag` 84 件（主張の試験を含む）。関連の `test_language_arrays`・`test_language_arrays_l12_l21`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_curriculum_gaps`・`test_ci_run_numbers`・`test_references_status`・`test_site_build`・`test_notebook_appendix` を含む 339 件を実行（merge 後。参照の件数の表と確認日の 3 件を直したあと、該当の 4 つの試験を再実行して OK）。
- ノートの STRICT（`MODELICALEARNING_STRICT_OMC=1`）: 手元で約 1 分、照合 60 件・不一致 0、`LANG-DIAG|…|columns` の行 12。`tests.marimo_strict` 7 件 OK。`marimo check`（ch・dd 全部）: 0 件。
- ブラウザ（`marimo_browser_check.py`）: ノート 1 本、部品 3、変化を確かめた 3、不具合 0（ボタンは約 60 秒）。
- `validate_repository.py`: 0 件。`build_figures.py --check`: 64 モジュール、706 ファイル、差 0。`check_docs.py`: 切れ 0 件。`build_slides.py`: 差 0。サイト（`npm ci` と build、`tests.test_site_build`）: 228 ページ、18 件 OK。
- yomiyasu: 読点を L1-5 で 4 か所、L2-8 で 1 か所外した。
- core 全体（`validate_all.py`、merge と manifest のあと）: 2918 件 PASS、FAIL 0、SKIP 0（約 25 分）。
- 通っていない・未実行: 1.27.2 での実行（新しい 19 モデル）。fmi・ssp・protocols・lang の任意群は未実行。

## 残したこと

- 1.27.2 の STRICT と診断の文面の確認（親）。
- `connect` で「足りない」と言われる例は作れなかった（ページに書いた）。
- diag の残り（L2-9 初期化の失敗、L3-2 診断のフラグ）と、名前の持ち分（S257）。
