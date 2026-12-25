# S249 `language-arrays-first`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s249-language-arrays-first` |
| worktree | `.git-worktree/s249-language-arrays-first` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S249-language-arrays-first/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。言語の資料（`book/deep-dive/language/`、S248 の骨格、書いたページ 0）の最初のページ L1-1「配列と for 方程式」を型どおりに書き、共有の部品 `src/marimo/_dd_language.py` と、CI の omc 1.27.2（STRICT）でも通る omc のセルのノート `dd_language_arrays.py` で、後続の書き手の道を固める。

## 決めたこと

- 題材は N 個のセルのコンクリート壁（0.2 m、物性は hvac L2-12 と同じで、`envelope.MATERIALS['concrete']` と試験で照合）。式の数が N（端を `for` の外に書く）と 2N + 1（面の熱流も未知数）に決まり、定常の直線・N 個の ODE の厳密解・連続の解析解という、版に依らない答えがある。
- CI の照合は厳密に決まる量だけ。許容は `Tolerance`（1e-10）の 1000 倍の 1e-7。手元の解く誤差は 8.2e-11〜8.1e-10 で、許容の 2 桁下。記録の末尾の桁には頼らない。
- method は `dassl` を明示し、モデルの `experiment(...)` を実行に渡す（1.28.0-dev は method 無しで `cvode`、1.27.2 は `dassl`）。N は `loadString` の派生クラスで変える。
- 壊したモデルは 5 件（添字の超過・式不足・式過剰・`(1:N) - 1`・N = 1）。診断は返り値で、CI の条件は「結果が出ず ok が偽」だけ。文面は `LANG-DIAG|…` の行でログに出す。
- 掘り下げ資料の数え方: 入口の一覧に「準備中」が残る系列は「書いている途中」で、3 つには入れない（`dd_sets`・`dd_planned`）。既定のまま進めた判断（所有者の確認待ち）。
- 図は `data/language-arrays-fig/`（`build_figures.py` が管理）、omc の記録は `data/language-arrays/`。
- 判断待ち（既定のまま進めた）: 数え方の恒久化、`tests/test_marimo_prose_numbers.py` への `dd_language` の分岐（既存の期待は緩めていない）。

## やったこと

- 新しく作った: `book/deep-dive/language/l1-1-arrays-for.md`・`exercises/arrays.md`、`src/Modelica/language-experiments/arrays/`（モデル 9 本と `refresh_language_arrays.py`）、`src/Python/language/{arrays,omc_run}.py`、`src/Python/figures/fig_language_arrays.py`、`src/marimo/{_dd_language,dd_language_arrays}.py`、`data/language-arrays/`（記録 8 ファイル）・`data/language-arrays-fig/`（SVG 2 枚）、`tests/test_language_arrays.py`・`tests/test_marimo_dd_language.py`、セッション文書、yomiyasu の記録、この記録。
- 変えた: `book/deep-dive/README.md`（決まりの節に部品の使い方 5 項目）、`book/deep-dive/language/index.md`（L1-1 を「あり」）、`book/glossary.md`（用語 4 件）、`book/references.md`・`doc/research/sources-book.json`（[1154]〜[1157]）、`data/curriculum-gaps-2026-12/coverage.csv`（L02 を「有」）、`doc/adr/0013-language-deep-dive-series.md`（数え方の追記）、`tests/test_entry_docs_counts.py`・`tests/test_marimo_prose_numbers.py`・`tests/test_fix_propagation_notebooks.py`・`tests/validation_groups.json`、入口の文書（README・HANDOFF・FILES・STATUS・`book/index.md`・`src/marimo/README.md`・`doc/plan/rebuild.md`・`doc/sessions/README.md`）。
- main の取り込み: 親の連絡どおり main が f42bebf に進み（S247、ノート 75→78）、`git merge main` で 8 ファイルが衝突した。ノートの本数は 78 に自分の分を足して 79（掘り下げ 43）、`_` で始まる部品は 7 に数え直し、main の記述に自分の数を入れて 1 行にまとめた。

## 検証

- 実行した（手元の omc 1.28.0-dev.beta.2。CI の 1.27.2 では未実行）: `refresh_language_arrays.py`（約 108 秒、rc 0）で記録を作り、ノートを `MODELICALEARNING_STRICT_OMC=1` で実行（約 70 秒、rc 0、`LANG-DIAG` 117 行）。`marimo check` は出力なし。
- 記録の数字: 式の数は WallDirect が N、WallFaceFlux が 2N + 1（N = 2・4・8・16・32）。連続の解析解との最大誤差は N = 2・4・8・16・32 で 1.23e-1・2.86e-2・7.79e-3・1.91e-3・4.74e-4 K（次数 2.10・1.88・2.03・2.01）。解く誤差は 8.2e-11〜8.1e-10 K。定常の直線との最大誤差は 2.2e-16・1.7e-15・2.5e-14 K。2 通りの書き方の最大差は 2.4e-15 K。
- 実ブラウザ（`marimo_browser_check.py`、借りた `.venv-browser`）: ノート 1 本、部品 4（セル数・時刻・壊したモデルの選択・omc のボタン）、すべて変化を確認、omc のボタンは約 78 秒で 70 件の量を照合して合わなかったのは 0 件、不具合 0。1 回目は `LANG-DIAG` の行の `Error:` をサーバーのログの例外と数えて 5 件が不具合になったため、行では `Error -` に替えて出すように直した（解説書 5 節）。
- 手元で全ノートの STRICT（`MODELICALEARNING_STRICT_OMC=1 sh scripts/marimo_check.sh`、main の取り込み後、`marimo check` 含む）: rc 0。
- core の全体（`validate_all.py`、手元、1652 秒、main の取り込み後）: 1 回目は PASS 2694・FAIL 2・SKIP 0。落ちたのは `test_ch07_msl_usage.Counts.test_only_package_mo_names_msl_classes` と `test_hvac_hx.Chapter07Watch.…`（`hvac-experiments` の外の `.mo` が `Modelica.Units.SI` を import していたため）。モデルを `Real` に直し、omc の記録を作り直した（数値の記録は変わらず、診断の行番号だけ変わった）。直したあと、この 2 件を含む `test_language_arrays`・`test_marimo_dd_language`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_deep_dive_shape`・`test_marimo_prose_numbers` の 129 件は OK。core の全体は直したあとに回し直していない（約 28 分のため）。
- 試験（手元、core）: `test_language_arrays` 33 件、`test_marimo_dd_language` 34 件（計 67 件。主張を 1 つずつ守る試験は 33 件）。代役の結果で STRICT の照合を動かし、正しい結果で通ること、許容を超えるずれ・式の数の誤り・定常のずれ・壊したモデルが結果を出す場合で落ちることを確かめた。
- `test_deep_dive_shape`・`test_curriculum_gaps`・`test_references_status`・`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`: OK（main の取り込み後）。ページの字数（`prose_chars`）は 3992。
- `check_docs.py`: 文書 1017 件・相対リンク 2220 件・切れ 0 件、スライド OK。`validate_repository.py`: 0 件のエラー。`build_figures.py --check`: 63 モジュール・704 ファイル・差 0・エラー 0（最初は `TOPIC` などの規約の違反 3 件が出て、図を `data/language-arrays-fig/` に移して直した）。サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci --ignore-scripts`、`npm run build`）: 223 ページ。
- 漏洩検査: コミットごとに、ステージした差分の絶対パス・ログイン名・ホスト名・お金に関わる語を grep して 0 件（試験が `/home/` の不在を確かめる文字列は除く）。`git log main..HEAD --format=%ae` は noreply のみ。
- 権限の拒否: 0 回。ただし、main の衝突を直す途中で、中身の無い標準入力の Python（`python3 -` 形式）を 1 回誤って実行した。何も実行されず、結果には影響しない。以後は使っていない。
- 外部の取得: 4 回（仕様 3.6 の arrays・equations・operators-and-expressions・statements-and-algorithm-sections）。いずれも HTTP 200、403 なし、User-Agent は既定。出典 [1154]〜[1157]（一部、2026-12-26）。
- yomiyasu: run 1 回と verify（ページ全文、候補 9 → 3）。
- 環境: `/tmp`（tmpfs 3.9 GB）が他のプロセスで満杯（空き 0〜7 MB）で、シェルの出力が切れることがあった。作業ファイルと omc の `TMPDIR` は `data/cache/`（`.gitignore` 済み）の下に置いた。`.venv-marimo` は別の worktree のものを読むだけで借りた（`MARIMO_VENV`）。
- CI の run ID: S249 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: ページ L1-1 の全文を読んだ。収束の次数を表の誤差から計算し直した（1.23e-1 / 2.86e-2 → 2.10、2.86e-2 / 7.79e-3 → 1.88、7.79e-3 / 1.91e-3 → 2.03、1.91e-3 / 4.74e-4 → 2.01）。セル中心の式の固有ベクトル `sin(nπx/L)` と固有値 `-(4α/Δx²) sin²(nπ/(2N))` は、内側の式と端の式（面の外に符号を反転したセルを置く形と同じ）に手で代入して確かめた。`omc_run.py` の `parse_check` の 2 つの文面の読み方と、`_dd_language.py` の実行・照合の部分を読んだ。台帳は [1154]〜[1157] の 4 件が足されただけで、既存の項目は変わっていない。字数は 3992。hvac のページ・関数・`.github/`・`scripts/` は変わっていない。ワーカーは 07 章の見張りの 2 件を直したあと core の全体を回し直していない（関連の 129 件だけ）。CI の全体と、`openmodelica` ジョブの 1.27.2 での実行は、main に入れたあとの run で確かめる（1.27.2 では未実行）。試験 67 件の中身とノートの本文は読んでいない。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- CI の 1.27.2 の run で、`dd_language_arrays.py` の STRICT の結果と `LANG-DIAG` の行を確認する（親）。`loadString` の派生クラス、checkModel の文面、`dassl` の扱いの順に疑う。
- `arrays` の残り 3 ページ（L1-2・L2-1・L2-2）と `diag`・`names` は、同じ部品に乗せる（解説書 5 節）。
- 出典は節ごとに読んだだけ。OpenModelica の手引きの診断の節は【未確認】。
