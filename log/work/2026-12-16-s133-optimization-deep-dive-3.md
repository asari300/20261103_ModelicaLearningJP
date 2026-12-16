# S133 `optimization-deep-dive-3`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s133-optimization-deep-dive-3` |
| worktree | `.git-worktree/s133-optimization-deep-dive-3` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S133-optimization-deep-dive-3/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

最適化の掘り下げ資料（8 ページ）に L1 の残り 3 ページ（L1-7 重み付き和とパレート前線、L1-9 多ステップの MPC と動的最適化の入口、L1-10 応答曲面とサロゲートの入口）を足す。標準ライブラリだけの実験、数値は `data/optimization/` の出力から、字数は 2500〜4000 字、出典は [420]〜[439]。試験は重くしない（新しい試験は別ファイル、既存の重複を可能なら減らす）。CI の結果: S133 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 決めたこと

- 多ステップの MPC は、36 章の `hvac_capstone.simulate` の PID の位置（`hv.PID`）に計画器を差し替えて動かす（部屋・電力量・逸脱の写しを作らない）。N = 1 は 36 章の MPC と同じ値（試験で見る）。
- 解法は、範囲 0〜6 kW への切り詰めと慣性の項つきの勾配法（自作）。前回の解を 1 刻みずらして初期値、1 反復の動きが 1e-5 kW 未満で停止。予報は完全に当たる仮定。
- パレートの設計は、36 章の 3 方式（R = 3）と MPC の罰則 `w` の族（14 設計。`w = 0.002` は MPC と同じなので除く）。第 2 目的は S2 と逸脱の両方。
- 失敗した実行の例のため、計画器が `w < 0` を拒否する検査を足した（既定のまま進めた）。
- 応答曲面は L1-1 のラテン超方格 16 点（種 127）と 30 × 30 の参照格子を再利用した。
- 既存ページの本文は変えず、「もっと深く」の節だけ書き換えた。L1-4 は同じ行の中で書き換え、字数を 4149 から 4145 に減らした。
- OpenModelica・商用ツールは実行していない（`optimize` の記述は [332]・[425] の原文だけ）。

## やったこと

- 実験: `src/Python/optimization/{horizon,pareto,surrogate}.py`、図のモジュール `fig_optimization.py` に 3 つの部（pareto_part・horizon_part・surrogate_part）、`data/optimization/` に CSV 8・SVG 3（既存のファイルはバイト不変）。
- ページ: `book/deep-dive/optimization/{l1-7-pareto-front,l1-9-multistep-mpc,l1-10-surrogate}.md`、入口 `index.md`（3 行を あり に、表のリンク）、既存 6 ページの「もっと深く」。
- 試験: `tests/test_optimization_experiments_2.py` 25 件（新規、core に登録）、`tests/test_deep_dive_shape.py` のページ一覧、`tests/test_optimization_experiments.py` の `PagesMatchTheOutput` を、図のモジュールの構築をクラスで 1 回にした（試験の中身・数値は同じ）。
- 文書: `book/glossary.md`（6 項）、`book/references.md`・`doc/research/sources-book.json`（[420]〜[427]、件数の表 265 → 273 と欠番の行）、セッション文書、索引、計画。
- 変えていない: `book/chapters/`、`site/`、`book/deep-dive/README.md`、`book/deep-dive/solvers/`、`src/Python/solvers/`、`CLAUDE.md`、`.github/`、`catalog/`。

## 検証

実行した（手元、Python 3.14.7、CPU idle 85% 以上で実行。1 回だけ他の作業と重なって 57% 使用の時があった）。

- `scripts/validate_all.py`（core）: PASS=505 FAIL=0 SKIP=0（157 秒）。
- `tests/test_optimization_experiments.py`: 53 件 OK。所要時間は変更前（同じ main で測定）51.3 秒、変更後 32.3 秒（図のモジュールの構築を 2 回から 1 回に。新しい実験の部は +1.1 秒を含む）。
- `tests/test_optimization_experiments_2.py`: 25 件 OK（約 0.5 秒）。`tests/test_deep_dive_shape.py`・`tests/test_references_status.py`・上の 2 つを合わせて 96 件 OK。
- `scripts/build_figures.py --check`: 26 モジュール、221 ファイル（210 + CSV 8 + SVG 3）、差 0、誤り 0。既存の `data/optimization/` のファイルは `git status` で変更なし（バイト不変）。
- `scripts/validate_repository.py`: 誤り 0。`build_slides.py`: 36 章 489 スライド、差分なし。`build_catalog.py build`: 差分なし。
- `check_docs.py`: 文書 540 件・相対リンク 1445 件・切れ 0 件（S133 のスライドも OK）。
- 字数（ページ、コード・表・見出し・出典を除く、試験と同じ数え方）: L1-7 3776、L1-9 3521、L1-10 3122。既存ページ（変更前 → 後）: L1-3 3850 → 3888、L1-4 4149 → 4145、L1-5 3570 → 3645、L1-6 3248 → 3273、L1-8 3217 → 3240、L1-11 3684 → 3709（L1-1・L1-2 は変更なし）。いずれも「もっと深く」の行だけ。
- 実験の実行時間（手元）: `fig_optimization.py` が約 27 秒（新しい 3 つの部は合計 1.1 秒。残りは S127・S129 の部で、`global_part` 12.5 秒、`search_part` 4.9 秒、`monte_carlo_part` 4.8 秒）。
- 章の字数: `book/chapters/` は変えていない。
- 出典: [420]〜[427] の 8 件（Crossref の API で書誌 7 件、`curl` で `ModelicaBuiltin.mo` の原文 1 件、`optimization.rst` の原文を再取得）。件数の表は本文 +1、要旨 +7、合計 265 → 273。

未実行: OpenModelica の `optimize`・`-override`、商用ツール、ガウス過程・ニューラルネット、予報に誤差を入れた MPC、marimo ノート、GitHub Actions（親がマージ後に確認）。

## 残したこと

- L2 の 8 ページ、L3 の 8 ページ（順番の提案は解説書の「次回」）。
- 出典の件数の表・欠番の行・用語集の末尾は、並行の S131・S132 と同じ場所なので、親が統合でそろえ直す。
- L1-4 の本文（94 行）と L1-5 の本文（74 行）に「L1-7 は準備中」の言い回しが残る（本文を変えない約束のため）。
