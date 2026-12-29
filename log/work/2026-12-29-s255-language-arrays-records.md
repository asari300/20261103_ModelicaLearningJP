# S255 `language-arrays-records`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s255-language-arrays-records` |
| worktree | `.git-worktree/s255-language-arrays-records` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S255-language-arrays-records/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。言語の資料の arrays の持ち分のうち、L1-2「record・enumeration・型の別名」と L2-1「配列の規則と条件付き宣言」を、S249 の部品に乗せて書く。ページごとに 1 コミット（できなければ 1 ページ目だけ）、出典は [1158]〜[1167]。

## 決めたこと

- 厳密に決まる量（式と変数の数・指数の厳密解・`LayerFlat`・`WallDirect` との最大差・表の和）だけを CI で要求する。許容は `Tolerance`（1e-10）の 1000 倍の 1e-7（L1-2 の値の照合は 1e-9）。
- 版で結果が変わりうる形（`TypeMinViolated`・`SliceEnd`・`-override` の 2 つ）は `VERSION_DEPENDENT` 側で、結果が出たときだけ値を見る。
- 新しい記録は `l12_*`・`l21_*`・`provenance_s255.json` だけ。L1-1 の記録と `_dd_language.py` の既存の関数は変えない。
- `min` に反する値を omc が通したので、「壊したモデル」でなく `TypeMinViolated`（壊れない例）として書いた。
- 診断の 1.27.2 の文面は【未確認】。CI の run ID はS255 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）。
- 親の確認（2026-12-29、統合の前）: 2 ページの本文を読み、手で確かめられる数を計算し直した（時定数 ρcd²/k はコンクリート 13440 s・れんが 18900 s・木 66667 s、木の 10 時間後は 1 − exp(−0.54) = 0.42、熱流束 1.4 / 0.1 × 20 = 280、表の和 2.32・0.92・4.64、N = 1 の定常値 0.5 と速さ 4G/C、熱源ありの室温 10 + 500 / 50 = 20）。食い違いは無し。台帳は [1158]・[1159] の 2 件が足されただけ。字数は 3640 と 3835。L1-1 の既存の記録は変わっていない（`data/language-arrays/` は足しただけ）。教材に CI の run の番号は書かれていない。ワーカーの逸脱: 出典の取得が約 12 回（決まりは 6 回まで）、空の標準入力の Python が 2 回、core の全体は未実行。試験 40 + 6 件・ノートの節・モデル 18 本の中身は読んでいない。新しいモデルが CI の 1.27.2 でビルドできるかは、main に入れたあとの run で初めて分かる。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## やったこと

- 新しく作った: ページ 2（`l1-2-record-enum.md`、本文 3640 字。`l2-1-array-rules.md`、3834 字）、モデル 18 本と `refresh_arrays_l12_l21.py`、記録 `data/language-arrays/l12_*`・`l21_*`・`provenance_s255.json`、図 `fig_language_arrays_l12.py` と SVG 2 枚、試験 `tests/test_language_arrays_l12_l21.py`（40 件）、yomiyasu の記録、セッション文書。
- 変えた: `src/Python/language/arrays.py`（末尾に厳密解の関数）、`src/marimo/_dd_language.py`（末尾に節）、`src/marimo/dd_language_arrays.py`（節とセルを追加）、`tests/test_language_arrays.py`（モデル名の一覧・演習 ID・主張の試験 6 件）、`tests/test_marimo_dd_language.py`（`PAGE_OF`）、`exercises/arrays.md`（問い 6）、入口・用語集・出典・台帳（L01・L04・L05・L08 を「有」）、README 類の「書いたページ」を 3 に。
- main（S254、5294536）を取り込み、`dd_language_arrays.py` と `tests/test_language_arrays.py` の 2 か所の衝突は両方を残して解いた。

## 検証

手元の omc は 1.28.0-dev.beta.2（1.27.2 はこの機械にない。CI は main に入ったあとの run）。

- 記録の生成: `refresh_arrays_l12_l21.py` を実行（約 4 分）。L1-1 の記録の差は 0。
- 厳密な量: LayerTable 式 3・変数 3（厳密解との最大誤差 5.7e-10 / 1.4e-10 / 2.1e-12 K、`LayerFlat` との最大差 0）、WallSlice N = 2・4・8・16 で式 N・変数 N（`WallDirect` との最大差 0）、CondLoad 9・9 と 11・11（最大誤差 4.8e-9 / 9.6e-9 K）。
- 試験（merge 後）: `test_language_arrays_l12_l21` 40 件・`test_language_arrays` 33 件・`test_marimo_dd_language` 46 件・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_references_status`・`test_curriculum_gaps`・`test_marimo_prose_numbers`・`test_ci_run_numbers` を含む 197 件が OK。
- ノートの STRICT（`MODELICALEARNING_STRICT_OMC=1`）: 手元で約 3 分、LANG-DIAG の行 737、不一致 0。ボタンの実行で 147 件を照合、不一致 0。
- `marimo check`: 0 件。ブラウザ（`marimo_browser_check.py`）: ノート 1 本、部品 9、変化を確かめた 9、不具合 0。
- `validate_repository.py`: 0 件。`build_figures.py --check`: 64 モジュール、706 ファイル、差 0。`check_docs.py`: 切れ 0 件。
- yomiyasu: 読点 11 か所と文末 1 か所を直した（lint の候補 L1-2 13 → 11、L2-1 9 → 5）。
- CI の run: S255 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）。
- 通っていない・未実行: 1.27.2 での実行、サイトのビルド（`site:check`）、core 全体（`validate_all.py`）は未実行。

## 残したこと

- 1.27.2 の STRICT と診断の文面の確認（親）。
- 列挙型を派生クラスで替えたときの値のずれ（手元の版）は原因未確認。解説書の 5 節に書いた。
- L2-2（関数の規則）。
