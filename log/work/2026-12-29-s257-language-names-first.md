# S257 `language-names-first`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s257-language-names-first` |
| worktree | `.git-worktree/s257-language-names-first` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S257-language-names-first/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。言語の資料の `names` の持ち分の最初の 2 ページ、L2-3「名前の解決と import」と L2-4「inner・outer と置換の落とし穴」を、S249 の部品に乗せて書く。1 ページ目を終えてから 2 ページ目。出典は [1170]〜[1179] から必要なだけ（使ったのは 1170〜1172）。

## 決めたこと

- 厳密に決まる量（選ばれた宣言の整数の値、式と変数の数、部屋の指数の厳密解、書き方を替えたときの値）だけを CI で要求する。許容は `Tolerance`（1e-10）の 1000 倍の 1e-7（lookup の値は 1e-9）。
- 版で変わりうる形（`ImportMulti`・`ImportClash`・`InnerOuterBare`・`InnerOuterOffset`・`NoInner`・`DeclModifier`・`ConstrModifier`・`UseInsulated`）は `VERSION_DEPENDENT` 側で、結果が出たときだけ値を見る。
- 親の連絡（S258、main 335b9c6）に従い、選ばれた宣言の値は、変数 `y` を 1 s 積分した状態 `Iy` の終わりの値で読む（1.27.2 は定数だけに束縛した変数の列を csv に出さないことがあった）。照合は `need_columns`・`last_values`・`guarded` を通し、モデルごとに包む。
- 共有の部品の変更は最小にした: `omc_run.py`（点つきのクラス名の対応を 2 行）、`_dd_language.py`（`experiment_of` の点つきの名前の対応と、末尾の節）、`test_marimo_dd_language.py`（`PAGE_OF`・`LIVE_CALL`）、`test_language_arrays_l12_l21.py`（台帳の番号の上限を 1170 の手前に）。
- ユーザーの判断は貯めて既定で進めた（解説書の「次回」に 4 件）。

## やったこと

- 新しく作った: ページ 2（`l2-3-name-lookup.md` 本文 3072 字、`l2-4-inner-outer.md` 3927 字）、モデル 15 本（`NameLab.mo`・`InnerLab.mo`・`ImportClash.mo`・`NoInner.mo`・`Broken*.mo`）と `refresh_names.py`、記録 `data/language-names/`、図 `fig_language_names.py` と SVG、`src/Python/language/names.py`、試験 `tests/test_language_names.py`（57 件）、ノート `src/marimo/dd_language_names.py`、演習 6 問、yomiyasu の記録、セッション文書。
- 変えた: 上の共有の部品、入口・用語集（5 件）・出典（[1170]〜[1172]）・台帳（L09・L16 を「有」）、README 類の「書いたページ」を 7 に（merge のあと。S256 の 2 ページを含む）、marimo のノートの本数 80 → 81（掘り下げ 44 → 45）。

## 検証

手元の omc は 1.28.0-dev.beta.2（1.27.2 はこの機械にない。CI は main に入ったあとの run）。

- 記録の生成: `refresh_names.py` を実行。式と変数の数は予想と全部一致。部屋の温度の厳密解との最大誤差は 2.0e-9〜8e-9 K。
- 厳密な量: lookup 12 モデルの値・式・変数、部屋 5 モデル（式・変数 8 と 8、4 と 4）、壊したモデル 11 件は結果なし。
- 試験: `test_language_names` 57 件（ページの主張の試験 27 件）。関連 13 モジュール（`test_language_arrays`・`test_language_arrays_l12_l21`・`test_marimo_dd_language`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_curriculum_gaps`・`test_references_status`・`test_ci_run_numbers` を含む）304 件が OK。
- ノートの STRICT（手元で `MODELICALEARNING_STRICT_OMC=1`）: 照合 68 件・不一致 0、版で変わる形 8 件・不一致 0、`LANG-DIAG` の行 646。
- `marimo check`: 0 件。ブラウザ（`marimo_browser_check.py`）: ノート 1 本、部品 3、変化を確かめた 3、不具合 0（ボタンで 76 件を照合、0 件が不一致、約 103 秒）。
- `validate_repository.py`: 0 件。`build_figures.py --check`: 65 モジュール、707 ファイル、差 0。`check_docs.py`: 切れ 0 件（文書 1048 件・相対リンク 2262 件）。サイト: `npm ci` とビルド 228 ページ、`tests/test_site_build.py` 18 件 OK。
- yomiyasu: 読点 11 か所を外した（lint の候補 L2-3 14 → 10、L2-4 13 → 12）。
- CI の run: 【親が記入】
- 通っていない・未実行: 1.27.2 での実行（診断の文面を含む）。core 全体（`validate_all.py`）は下の締めの欄に書く。

## 残したこと

- 1.27.2 の STRICT と診断の文面の確認（親）。点つきの名前・状態の積分・`inner outer` が 1.27.2 でビルドできるかは未確認。
- 制約の型に無い要素へのアクセスの規則は、仕様で読んだ節に見つからなかった【未確認】。
- `names` の残りは L2-6。
