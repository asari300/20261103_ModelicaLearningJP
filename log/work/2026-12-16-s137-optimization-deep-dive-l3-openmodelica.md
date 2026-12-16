# S137 `optimization-deep-dive-l3-openmodelica`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s137-optimization-deep-dive-l3-openmodelica` |
| worktree | `.git-worktree/s137-optimization-deep-dive-l3-openmodelica` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S137-optimization-deep-dive-l3-openmodelica/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

最適化の掘り下げ資料に、手元の omc 1.27.2（MSL 4.1.0）を実際に動かす L3 の 3 ページ（L3-1 `-override` の掃引、L3-3 前進感度、L3-4 動的最適化）を足す。動かなかったことは動かなかったと書く。数値はページに直書きせず CSV から、字数は 2500〜4000 字、出典は [500]〜[519]。S137 自身の CI は、マージ後に親が確かめる（S137 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く））。

## 決めたこと

- モデルは `src/Modelica/optimization-experiments/`、omc を呼ぶのは `refresh_optimization_om.py` だけ。結果は `data/optimization-om/` の CSV 10 本と `provenance.json`。試験は CSV だけを読む（omc を呼ばない）。
- 実行時間は CSV に入れず、ページには桁だけ（1 回 0.02 s の桁、ビルド数秒、Ipopt 本体 0.01 s の桁）。
- L3-4 は手引きの `objective=` の形が効かなかった結果をそのまま書き、不具合とは断定しない。注釈の形を自作の Python の最適解と比べた。
- 既存ページは「もっと深く」の行だけ変更。L1-4 は 4145 字から 4144 字。
- `Modelica.Constants.pi` は、`src/Modelica` の `.mo` に MSL のクラス名を書かない既存の試験（`test_ch07_msl_usage`）に落ちたので、リテラルの π に替えた（CSV はバイト不変）。

## やったこと

- 実験: `OptimizationExperiments.mo`・`OptimalControl.mo`・`refresh_optimization_om.py`、`src/Python/figures/fig_optimization_om.py`（13 項目の比較。1 つでも不一致なら構築が失敗）、`data/optimization-om/`（CSV・SVG 2・README・`provenance.json`）。
- ページ: `book/deep-dive/optimization/{l3-1-omc-override-sweep,l3-3-omc-forward-sensitivity,l3-4-omc-optimize}.md`、入口 `index.md`、既存 6 ページの「もっと深く」（L1-1・L1-2・L1-4・L1-5・L1-9・L1-11）。
- 試験: `tests/test_optimization_om_results.py` 22 件（新規、core に登録）、`tests/test_deep_dive_shape.py` のページ一覧。
- 文書: `book/glossary.md`（4 項）、`book/references.md`・`doc/research/sources-book.json`（[500]〜[505]、件数の表 本文 154 → 159、要旨 117 → 118、合計 291 → 297、番号のある出典 289 → 295）、セッション文書、索引、計画。
- 変えていない: `book/chapters/`、`site/`、`.github/`、`catalog/`、`CLAUDE.md`、`book/deep-dive/solvers/`、既存の `data/` のファイル。

## 検証

実行した（手元、Python 3.14.7、omc 1.27.2、CPU idle 90% 以上で実行）。

- 実験: 掃引 42 点（成功 36、失敗 6。L1-1 と同じ点）、`-override` の探り 15 例、前進感度（IDA の行 12、差分の行 28、落とし穴 7）、最適化 9 回（すべて Ipopt 3.14.19・MUMPS 5.8.1 で「Optimal Solution Found」）、Optimica なしの 2 例。再実行で CSV はバイト不変。
- `tests/test_optimization_om_results.py`: 22 件 OK（0.01 秒）。`test_deep_dive_shape`・`test_references_status` と合わせて 40 件 OK。
- `scripts/validate_all.py`（core）: PASS=550 FAIL=0 SKIP=0。
- `scripts/build_figures.py`: 28 モジュール 255 ファイル、`--check` は差 0・誤り 0。
- `scripts/build_slides.py`: 36 章 489 スライド。`scripts/validate_repository.py`・`check_docs.py`: 最終の結果は締めの節に記す。
- `mise run site:check`: 14 件 OK（11.2 秒、ビルドの確認のみ）。
- 字数（ページ、コード・表・見出し・出典を除く）: L3-1 3919、L3-3 3727、L3-4 3862。既存ページ（前 → 後）: L1-1 3896 → 3919、L1-2 3934 → 3966、L1-4 4145 → 4144、L1-5 3709 → 3749、L1-9 3521 → 3552、L1-11 3709 → 3757（「もっと深く」の行だけ）。
- 出典: [500]〜[505] の 6 件（本文 5、要旨 1）。

未実行: OMPython・OMSens、`optimizerNP=3` の精度の検証、商用ツール、階層やイベントのあるモデルの感度、`objective=` の原因の切り分け、GitHub Actions（親がマージ後に確認）。

## 残したこと

- 所有者の判断待ちは `doc/sessions/S137-optimization-deep-dive-l3-openmodelica/解説書.md` の「次回」に 1 件 1 行。
- 出典の件数の表・欠番の行・用語集の末尾・索引・計画の表は、並行の S135・S136 と同じ場所なので、親が統合でそろえ直す。
- L1-1 の本文の「併用できない」（`-override` と `-overrideFile`）と L1-2 の本文の「very short preliminary」の帰属は、本文を変えない約束のため L3-1・L3-3 に事実を書いた。
